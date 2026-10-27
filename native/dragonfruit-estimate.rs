// SPDX-License-Identifier: AGPL-3.0-or-later
// Compiled as an additional binary in the pinned DragonFruit CLI crate.
use clap::Parser;
use dragonfruit_cli::io::{compute_bbox, load_binary_stl, read_positions_bin, write_binary_stl};
use dragonfruit_islands::{
    model::Connectivity,
    rle::{rle_encode, rle_label_components},
};
use dragonfruit_slicing_engine::geometry::{parse_triangles, Triangle};
use serde::Deserialize;
use serde_json::json;
use std::collections::{BTreeMap, HashMap};
use std::path::PathBuf;
use std::time::Instant;

#[derive(Parser)]
struct Args {
    input: PathBuf,
    #[arg(long)]
    settings_json: String,
    #[arg(long)]
    output_mesh: Option<PathBuf>,
    #[arg(long)]
    json: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    material_density_g_ml: f64,
    exposure_time_s: f64,
    bottom_exposure_time_s: f64,
    bottom_layer_count: u32,
    lift_distance_mm: f64,
    lift_speed_mm_min: f64,
    retract_speed_mm_min: f64,
    wait_before_exposure_s: f64,
    wait_after_exposure_s: f64,
    layer_height_mm: f64,
    build_width_mm: f64,
    build_depth_mm: f64,
    auto_supports: bool,
    object_elevation_mm: f64,
    scan_pixel_size_mm: f64,
    support_spacing_mm: f64,
    support_pillar_diameter_mm: f64,
    support_tip_diameter_mm: f64,
    support_head_height_mm: f64,
    support_base_diameter_mm: f64,
    support_base_height_mm: f64,
    threads: u32,
}

impl Settings {
    fn validate(&self) -> Result<(), String> {
        for (name, value) in [
            ("material_density_g_ml", self.material_density_g_ml),
            ("exposure_time_s", self.exposure_time_s),
            ("bottom_exposure_time_s", self.bottom_exposure_time_s),
            ("lift_speed_mm_min", self.lift_speed_mm_min),
            ("retract_speed_mm_min", self.retract_speed_mm_min),
            ("layer_height_mm", self.layer_height_mm),
            ("build_width_mm", self.build_width_mm),
            ("build_depth_mm", self.build_depth_mm),
            ("scan_pixel_size_mm", self.scan_pixel_size_mm),
            ("support_spacing_mm", self.support_spacing_mm),
            (
                "support_pillar_diameter_mm",
                self.support_pillar_diameter_mm,
            ),
            ("support_tip_diameter_mm", self.support_tip_diameter_mm),
            ("support_head_height_mm", self.support_head_height_mm),
            ("support_base_diameter_mm", self.support_base_diameter_mm),
            ("support_base_height_mm", self.support_base_height_mm),
        ] {
            if !value.is_finite() || value <= 0.0 {
                return Err(format!("{name} must be finite and positive"));
            }
        }
        for value in [
            self.lift_distance_mm,
            self.wait_before_exposure_s,
            self.wait_after_exposure_s,
            self.object_elevation_mm,
        ] {
            if !value.is_finite() || value < 0.0 {
                return Err("Distances and waits must be finite and non-negative".into());
            }
        }
        if self.threads == 0 || self.threads > 32 {
            return Err("threads must be between 1 and 32".into());
        }
        if self.support_tip_diameter_mm > self.support_pillar_diameter_mm
            || self.support_pillar_diameter_mm > self.support_base_diameter_mm
            || self.support_base_diameter_mm > self.support_spacing_mm
        {
            return Err(
                "Require tip diameter <= pillar diameter <= base diameter <= spacing".into(),
            );
        }
        if self.auto_supports && self.object_elevation_mm <= 0.0 {
            return Err("Automatic supports require a positive object_elevation_mm".into());
        }
        Ok(())
    }

    fn print_time(&self, layers: u32) -> f64 {
        let bottom = layers.min(self.bottom_layer_count) as f64;
        let normal = layers as f64 - bottom;
        let travel = 60.0
            * self.lift_distance_mm
            * (1.0 / self.lift_speed_mm_min + 1.0 / self.retract_speed_mm_min);
        bottom * self.bottom_exposure_time_s
            + normal * self.exposure_time_s
            + layers as f64 * (travel + self.wait_before_exposure_s + self.wait_after_exposure_s)
    }
}

type Vertex = [u32; 3];

fn vertex_key(values: &[f32]) -> Vertex {
    values
        .try_into()
        .map(|v: &[f32; 3]| v.map(|x| if x == 0.0 { 0 } else { x.to_bits() }))
        .unwrap()
}

fn weld_precision(flat: &mut Vec<f32>) {
    // Match the island rasterizer's 1e-5 mm loop-stitching precision.
    for value in flat.iter_mut() {
        *value = ((*value as f64 * 100_000.0).round() / 100_000.0) as f32;
    }
    let mut length = 0;
    for start in (0..flat.len()).step_by(9) {
        let t = &flat[start..start + 9];
        let u = [
            t[3] as f64 - t[0] as f64,
            t[4] as f64 - t[1] as f64,
            t[5] as f64 - t[2] as f64,
        ];
        let v = [
            t[6] as f64 - t[0] as f64,
            t[7] as f64 - t[1] as f64,
            t[8] as f64 - t[2] as f64,
        ];
        let cross = [
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        ];
        if cross.iter().map(|x| x * x).sum::<f64>() < 1e-20 {
            continue;
        }
        flat.copy_within(start..start + 9, length);
        length += 9;
    }
    flat.truncate(length);
}

fn mesh_volume(flat: &[f32]) -> Result<f64, String> {
    let mut edges: HashMap<(Vertex, Vertex), (u32, i32)> = HashMap::new();
    let mut volume = 0.0;
    for triangle in flat.chunks_exact(9) {
        let a = vertex_key(&triangle[0..3]);
        let b = vertex_key(&triangle[3..6]);
        let c = vertex_key(&triangle[6..9]);
        if a == b || b == c || c == a {
            continue;
        }
        for (u, v) in [(a, b), (b, c), (c, a)] {
            let (key, direction) = if u < v { ((u, v), 1) } else { ((v, u), -1) };
            let entry = edges.entry(key).or_default();
            entry.0 += 1;
            entry.1 += direction;
        }
        let v: [f64; 9] = std::array::from_fn(|i| triangle[i] as f64);
        volume += (v[0] * (v[4] * v[8] - v[5] * v[7]) - v[1] * (v[3] * v[8] - v[5] * v[6])
            + v[2] * (v[3] * v[7] - v[4] * v[6]))
            / 6.0;
    }
    if edges.is_empty() || edges.values().any(|&(count, wind)| count != 2 || wind != 0) {
        return Err("Material estimation requires a closed, consistently oriented mesh".into());
    }
    if volume.abs() <= 1e-12 {
        return Err("Mesh has zero enclosed volume".into());
    }
    Ok(volume.abs())
}

fn mesh_components(triangles: &[Triangle]) -> Vec<usize> {
    fn root(parents: &mut [usize], mut id: usize) -> usize {
        while parents[id] != id {
            parents[id] = parents[parents[id]];
            id = parents[id];
        }
        id
    }

    let mut parents: Vec<_> = (0..triangles.len()).collect();
    let mut edges = HashMap::new();
    for (id, triangle) in triangles.iter().enumerate() {
        let vertices =
            [&triangle.a, &triangle.b, &triangle.c].map(|v| vertex_key(&[v.x, v.y, v.z]));
        for (a, b) in [
            (vertices[0], vertices[1]),
            (vertices[1], vertices[2]),
            (vertices[2], vertices[0]),
        ] {
            let edge = if a < b { (a, b) } else { (b, a) };
            if let Some(&neighbor) = edges.get(&edge) {
                let a = root(&mut parents, id);
                let b = root(&mut parents, neighbor);
                parents[a.max(b)] = a.min(b);
            } else {
                edges.insert(edge, id);
            }
        }
    }
    (0..triangles.len())
        .map(|id| root(&mut parents, id))
        .collect()
}

struct XYIndex<'a> {
    triangles: &'a [Triangle],
    cells: HashMap<(i32, i32), Vec<usize>>,
    cell_mm: f64,
    components: Vec<usize>,
}

impl<'a> XYIndex<'a> {
    fn new(triangles: &'a [Triangle], cell_mm: f64) -> Self {
        let mut cells: HashMap<(i32, i32), Vec<usize>> = HashMap::new();
        for (id, t) in triangles.iter().enumerate() {
            let xs = [t.a.x as f64, t.b.x as f64, t.c.x as f64];
            let ys = [t.a.y as f64, t.b.y as f64, t.c.y as f64];
            let min_x = (xs.into_iter().fold(f64::INFINITY, f64::min) / cell_mm).floor() as i32;
            let max_x = (xs.into_iter().fold(f64::NEG_INFINITY, f64::max) / cell_mm).floor() as i32;
            let min_y = (ys.into_iter().fold(f64::INFINITY, f64::min) / cell_mm).floor() as i32;
            let max_y = (ys.into_iter().fold(f64::NEG_INFINITY, f64::max) / cell_mm).floor() as i32;
            for y in min_y..=max_y {
                for x in min_x..=max_x {
                    cells.entry((x, y)).or_default().push(id);
                }
            }
        }
        Self {
            triangles,
            cells,
            cell_mm,
            components: mesh_components(triangles),
        }
    }

    fn intersections(&self, x: f64, y: f64) -> Option<Vec<(f64, usize)>> {
        let cell = (
            (x / self.cell_mm).floor() as i32,
            (y / self.cell_mm).floor() as i32,
        );
        let mut hits = Vec::new();
        for &id in self.cells.get(&cell).into_iter().flatten() {
            let t = &self.triangles[id];
            let (ax, ay, az) = (t.a.x as f64, t.a.y as f64, t.a.z as f64);
            let (bx, by, bz) = (t.b.x as f64, t.b.y as f64, t.b.z as f64);
            let (cx, cy, cz) = (t.c.x as f64, t.c.y as f64, t.c.z as f64);
            let d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
            if d.abs() < 1e-15 {
                continue;
            }
            let u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d;
            let v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d;
            let w = 1.0 - u - v;
            if u >= -1e-8 && v >= -1e-8 && w >= -1e-8 {
                // Retry rays on shared edges instead of counting either
                // duplicate triangle hits or tangent touches as solid crossings.
                if u.min(v).min(w) <= 1e-8 {
                    return None;
                }
                hits.push((
                    u * az + v * bz + w * cz,
                    if d > 0.0 { 1 } else { -1 },
                    self.components[id],
                ));
            }
        }
        hits.sort_by(|a, b| a.0.total_cmp(&b.0));
        let mut crossings = Vec::new();
        let mut start = 0;
        let mut winding = 0;
        while start < hits.len() {
            let mut end = start + 1;
            while end < hits.len() && (hits[end].0 - hits[start].0).abs() < 1e-5 {
                end += 1;
            }
            let next_winding = winding + hits[start..end].iter().map(|hit| hit.1).sum::<i32>();
            // Non-zero winding preserves cavities and merges overlapping solids.
            if (winding == 0) != (next_winding == 0) {
                crossings.push((hits[start].0, hits[start].2));
            }
            winding = next_winding;
            start = end;
        }
        (winding == 0).then_some(crossings)
    }
}

#[derive(Clone, Copy)]
struct Column {
    x: f64,
    y: f64,
    bottom: f64,
    top: f64,
    component: usize,
}

fn frustum_volume(z0: f64, z1: f64, d0: f64, d1: f64) -> f64 {
    std::f64::consts::PI * (z1 - z0) * (d0 * d0 + d0 * d1 + d1 * d1) / 12.0
}

impl Column {
    fn sections(&self, settings: &Settings) -> [(f64, f64, f64, f64); 3] {
        let height = self.top - self.bottom;
        let base_h = settings.support_base_height_mm.min(height / 3.0);
        let head_h = settings.support_head_height_mm.min(height / 3.0);
        let pillar = settings.support_pillar_diameter_mm;
        let base = if self.bottom <= 1e-5 {
            settings.support_base_diameter_mm
        } else {
            settings.support_tip_diameter_mm
        };
        [
            (self.bottom, self.bottom + base_h, base, pillar),
            (self.bottom + base_h, self.top - head_h, pillar, pillar),
            (
                self.top - head_h,
                self.top,
                pillar,
                settings.support_tip_diameter_mm,
            ),
        ]
    }

    fn volume(&self, settings: &Settings) -> f64 {
        self.sections(settings)
            .into_iter()
            .map(|(a, b, c, d)| frustum_volume(a, b, c, d))
            .sum()
    }

    fn append_mesh(&self, flat: &mut Vec<f32>, settings: &Settings) {
        let sides = 32;
        for (section, (z0, z1, d0, d1)) in self.sections(settings).into_iter().enumerate() {
            for i in 0..sides {
                let a = i as f64 * std::f64::consts::TAU / sides as f64;
                let b = (i + 1) as f64 * std::f64::consts::TAU / sides as f64;
                let point = |angle: f64, z: f64, diameter: f64| {
                    [
                        (self.x + angle.cos() * diameter / 2.0) as f32,
                        (self.y + angle.sin() * diameter / 2.0) as f32,
                        z as f32,
                    ]
                };
                let p0 = point(a, z0, d0);
                let p1 = point(b, z0, d0);
                let p2 = point(b, z1, d1);
                let p3 = point(a, z1, d1);
                for p in [p0, p1, p2, p0, p2, p3] {
                    flat.extend(p);
                }
                if section == 0 {
                    for p in [[self.x as f32, self.y as f32, z0 as f32], p1, p0] {
                        flat.extend(p);
                    }
                }
                if section == 2 {
                    for p in [[self.x as f32, self.y as f32, z1 as f32], p3, p2] {
                        flat.extend(p);
                    }
                }
            }
        }
    }
}

struct ProjectedContact {
    col: i32,
    row: usize,
    column: Column,
}

struct SupportProjection {
    width: i32,
    height: usize,
    contacts_by_layer: BTreeMap<u32, HashMap<(i32, usize), Column>>,
}

fn project_contacts(
    triangles: &[Triangle],
    settings: &Settings,
) -> Result<SupportProjection, String> {
    let bbox = compute_bbox(triangles);
    let px = settings.scan_pixel_size_mm;
    let step = settings.layer_height_mm;
    let width = ((bbox.max_x as f64 - bbox.min_x as f64) / px)
        .ceil()
        .max(1.0);
    let height = ((bbox.max_y as f64 - bbox.min_y as f64) / px)
        .ceil()
        .max(1.0);
    let layers = bbox.max_z as f64 / step;
    if width * height * layers.ceil() > 200_000_000.0 {
        return Err("Support scan is too large; increase scan_pixel_size_mm".into());
    }
    let (width, height) = (width as i32, height as usize);
    let index = XYIndex::new(
        triangles,
        2.0_f64.max((bbox.max_x - bbox.min_x) as f64 / 64.0),
    );
    let projected = std::thread::scope(|scope| {
        let mut workers = Vec::new();
        let rows_per_worker = height.div_ceil(settings.threads as usize);
        for start_row in (0..height).step_by(rows_per_worker) {
            let index = &index;
            workers.push(scope.spawn(move || -> Result<Vec<ProjectedContact>, String> {
                let mut contacts = Vec::new();
                for row in start_row..(start_row + rows_per_worker).min(height) {
                    for col in 0..width {
                        let grid_x = bbox.min_x as f64 + (col as f64 + 0.5) * px;
                        let grid_y = bbox.max_y as f64 - (row as f64 + 0.5) * px;
                        // Perturb ambiguous rays by at most two mesh-welding
                        // units; keep the resolved position for column geometry.
                        let jitter = 2e-5_f64.min(px / 100.0);
                        let (x, y, crossings) = [(0.0, 0.0), (jitter, jitter / 2.0),
                            (-jitter, jitter / 2.0), (jitter / 2.0, -jitter)]
                            .into_iter()
                            .find_map(|(dx, dy)| {
                                let (x, y) = (grid_x + dx, grid_y + dy);
                                index.intersections(x, y).map(|hits| (x, y, hits))
                            })
                            .ok_or_else(|| format!("Ambiguous solid intervals near ({grid_x}, {grid_y}); repair the mesh"))?;
                        let mut bottom = 0.0;
                        for solid in crossings.chunks_exact(2) {
                            let (top, component) = solid[0];
                            if top - bottom > step + 1e-5 {
                                contacts.push(ProjectedContact {
                                    col,
                                    row,
                                    column: Column {
                                        x,
                                        y,
                                        bottom,
                                        top,
                                        component,
                                    },
                                });
                            }
                            bottom = solid[1].0;
                        }
                    }
                }
                Ok(contacts)
            }));
        }
        let mut contacts = Vec::new();
        for worker in workers {
            contacts.extend(
                worker
                    .join()
                    .map_err(|_| "Support projection worker failed")??,
            );
        }
        Ok::<_, String>(contacts)
    })?;
    let mut contacts_by_layer: BTreeMap<u32, HashMap<(i32, usize), Column>> = BTreeMap::new();
    for contact in projected {
        let layer = (contact.column.top / step + 1e-7).floor() as u32;
        contacts_by_layer
            .entry(layer)
            .or_default()
            .insert((contact.col, contact.row), contact.column);
    }
    Ok(SupportProjection {
        width,
        height,
        contacts_by_layer,
    })
}

fn support_candidates(
    projection: &SupportProjection,
    contacts: &HashMap<(i32, usize), Column>,
    lattice: i32,
    phase: i32,
) -> Vec<(i32, usize)> {
    let mut pixels = vec![0; projection.width as usize * projection.height];
    for &(col, row) in contacts.keys() {
        pixels[row * projection.width as usize + col as usize] = 1;
    }
    let mask = rle_encode(&pixels, projection.width, projection.height as i32);
    let (labels, _) = rle_label_components(&mask, Connectivity::Four);
    let mut fallback = BTreeMap::new();
    let mut candidates = Vec::new();
    for (row, runs) in labels.rows.iter().enumerate() {
        for run in runs {
            for col in run.start..run.start + run.length {
                let component = contacts[&(col, row)].component;
                fallback.entry((run.id, component)).or_insert((col, row));
                if row as i32 % lattice == phase && col.rem_euclid(lattice) == phase {
                    candidates.push((col, row));
                }
            }
        }
    }
    candidates.extend(fallback.into_values());
    candidates
}

fn generate_supports(triangles: &[Triangle], settings: &Settings) -> Result<Vec<Column>, String> {
    let projection = project_contacts(triangles, settings)?;
    let px = settings.scan_pixel_size_mm;
    let step = settings.layer_height_mm;
    let spacing = settings.support_spacing_mm;
    let lattice = (spacing / px).ceil().max(1.0) as i32;
    let phase = ((settings.support_tip_diameter_mm / (2.0 * px)).ceil() as i32).min(lattice - 1);
    let mut columns: Vec<Column> = Vec::new();
    let mut covered: HashMap<(i32, i32), Vec<usize>> = HashMap::new();
    for contacts in projection.contacts_by_layer.values() {
        for (col, row) in support_candidates(&projection, contacts, lattice, phase) {
            let p = contacts[&(col, row)];
            let cell = (
                (p.x / spacing).floor() as i32,
                (p.y / spacing).floor() as i32,
            );
            let duplicate = (-1..=1).any(|dy| {
                (-1..=1).any(|dx| {
                    covered
                        .get(&(cell.0 + dx, cell.1 + dy))
                        .into_iter()
                        .flatten()
                        .any(|&i| {
                            let old = columns[i];
                            old.component == p.component
                                && (old.bottom - p.bottom).abs() < step * 2.0
                                && (old.top - p.top).abs() < spacing
                                && (old.x - p.x).hypot(old.y - p.y) < spacing - 1e-6
                        })
                })
            });
            if !duplicate {
                if columns.len() >= 20_000 {
                    return Err("More than 20000 supports required; adjust support spacing".into());
                }
                covered.entry(cell).or_default().push(columns.len());
                columns.push(p);
            }
        }
    }
    if columns.is_empty() {
        return Err("Support scan found no contacts; use a finer scan_pixel_size_mm".into());
    }
    Ok(columns)
}

fn run(args: Args) -> Result<(), String> {
    let started = Instant::now();
    let settings: Settings =
        serde_json::from_str(&args.settings_json).map_err(|e| e.to_string())?;
    settings.validate()?;
    let mut flat = if args.input.extension().and_then(|x| x.to_str()) == Some("bin") {
        read_positions_bin(&args.input)?
    } else {
        load_binary_stl(&args.input)?
    };
    if flat.is_empty() || flat.len() % 9 != 0 || flat.iter().any(|x| !x.is_finite()) {
        return Err("Input must contain finite triangle coordinates".into());
    }
    weld_precision(&mut flat);
    if flat.is_empty() {
        return Err("Mesh has no non-degenerate triangles".into());
    }
    let original = parse_triangles(&flat);
    let bbox = compute_bbox(&original);
    let margin = if settings.auto_supports {
        settings.support_base_diameter_mm
    } else {
        0.0
    };
    if (bbox.max_x - bbox.min_x) as f64 + margin > settings.build_width_mm
        || (bbox.max_y - bbox.min_y) as f64 + margin > settings.build_depth_mm
    {
        return Err("Model and support bases do not fit the configured build plate".into());
    }
    let elevation = if settings.auto_supports {
        settings.object_elevation_mm
    } else {
        0.0
    };
    let center_x = (bbox.min_x as f64 + bbox.max_x as f64) / 2.0;
    let center_y = (bbox.min_y as f64 + bbox.max_y as f64) / 2.0;
    for p in flat.chunks_exact_mut(3) {
        p[0] = (p[0] as f64 - center_x) as f32;
        p[1] = (p[1] as f64 - center_y) as f32;
        p[2] = (p[2] as f64 - bbox.min_z as f64 + elevation) as f32;
    }
    let model_volume = mesh_volume(&flat)?;
    let triangles = parse_triangles(&flat);
    let columns = if settings.auto_supports {
        generate_supports(&triangles, &settings)?
    } else {
        Vec::new()
    };
    let support_volume: f64 = columns.iter().map(|c| c.volume(&settings)).sum();
    let max_z = compute_bbox(&triangles).max_z as f64;
    let ratio = max_z / settings.layer_height_mm;
    let layers = (ratio - 1e-6_f64.max(ratio.abs() * 1e-7)).ceil().max(1.0) as u32;
    if let Some(path) = &args.output_mesh {
        for column in &columns {
            column.append_mesh(&mut flat, &settings);
        }
        write_binary_stl(path, &flat)?;
    }
    let model_ml = model_volume / 1000.0;
    let support_ml = support_volume / 1000.0;
    let total = model_ml + support_ml;
    println!(
        "{}",
        json!({
            "material_ml":total,"material_g":total*settings.material_density_g_ml,
            "model_material_ml":model_ml,"model_material_g":model_ml*settings.material_density_g_ml,
            "support_material_ml":support_ml,"support_material_g":support_ml*settings.material_density_g_ml,
            "estimated_print_time":settings.print_time(layers),"layers":layers,"support_count":columns.len(),
            "support_strategy":"columns_v1","calculation_time":started.elapsed().as_secs_f64(),
            "output_mesh":args.output_mesh,
        })
    );
    Ok(())
}

fn main() {
    if let Err(error) = run(Args::parse()) {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cylinder_volume() {
        assert!((frustum_volume(0.0, 10.0, 2.0, 2.0) - 10.0 * std::f64::consts::PI).abs() < 1e-10);
    }
    #[test]
    fn open_mesh_rejected() {
        assert!(mesh_volume(&[0., 0., 0., 1., 0., 0., 0., 1., 0.])
            .unwrap_err()
            .contains("closed"));
    }
    #[test]
    fn zero_is_canonicalized() {
        assert_eq!(vertex_key(&[0., 0., 0.]), vertex_key(&[-0., 0., 0.]));
    }
}
