// SPDX-License-Identifier: AGPL-3.0-or-later
use crate::core_io::{compute_bbox, load_binary_stl, read_positions_bin, write_binary_stl};
use dragonfruit_islands::{
    model::Connectivity,
    rle::{rle_encode, rle_label_components},
};
use dragonfruit_slicing_engine::geometry::{parse_triangles, Triangle};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};
use std::path::PathBuf;
use std::time::Instant;

const WELD_SCALE: f64 = 100_000.0;
const MAX_PROJECTION_HEADER_BYTES: usize = 48 * 1024 * 1024;

#[derive(Serialize)]
pub struct Estimate {
    pub material_g: f64,
    pub material_ml: f64,
    pub model_material_g: f64,
    pub model_material_ml: f64,
    pub support_material_g: f64,
    pub support_material_ml: f64,
    pub estimated_print_time: f64,
    pub layers: u32,
    pub support_count: usize,
    pub support_strategy: &'static str,
    pub calculation_time: f64,
    pub output_mesh: Option<PathBuf>,
    pub model_triangle_count: usize,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Settings {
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
    pub threads: u32,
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
        *value = ((*value as f64 * WELD_SCALE).round() / WELD_SCALE) as f32;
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

fn shell_contains(faces: &[&[f32]], point: [f64; 3]) -> bool {
    for axis in 0..3 {
        let coordinates = faces
            .iter()
            .flat_map(|t| [t[axis], t[axis + 3], t[axis + 6]]);
        let min = coordinates.clone().fold(f32::INFINITY, f32::min) as f64;
        let max = coordinates.fold(f32::NEG_INFINITY, f32::max) as f64;
        if point[axis] < min || point[axis] > max {
            return false;
        }
    }
    let dot = |a: [f64; 3], b: [f64; 3]| a.iter().zip(b).map(|(a, b)| a * b).sum::<f64>();
    let angle: f64 = faces
        .iter()
        .map(|t| {
            let [a, b, c] =
                [0, 3, 6].map(|offset| std::array::from_fn(|i| t[offset + i] as f64 - point[i]));
            let [la, lb, lc] = [a, b, c].map(|v| dot(v, v).sqrt());
            let cross = [
                b[1] * c[2] - b[2] * c[1],
                b[2] * c[0] - b[0] * c[2],
                b[0] * c[1] - b[1] * c[0],
            ];
            2.0 * dot(a, cross)
                .atan2(la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb)
        })
        .sum();
    angle.abs() > std::f64::consts::TAU
}

pub fn mesh_volume(flat: &[f32], components: &[usize]) -> Result<f64, String> {
    let mut edges: HashMap<(Vertex, Vertex), (u32, i32)> = HashMap::new();
    let mut shells: BTreeMap<usize, (f64, Vec<&[f32]>)> = BTreeMap::new();
    for (triangle, &component) in flat.chunks_exact(9).zip(components) {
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
        let (volume, faces) = shells.entry(component).or_default();
        faces.push(triangle);
        *volume += (v[0] * (v[4] * v[8] - v[5] * v[7]) - v[1] * (v[3] * v[8] - v[5] * v[6])
            + v[2] * (v[3] * v[7] - v[4] * v[6]))
            / 6.0;
    }
    if edges.is_empty() || edges.values().any(|&(count, wind)| count != 2 || wind != 0) {
        return Err("Material estimation requires a closed, consistently oriented mesh".into());
    }
    if shells.values().any(|(volume, _)| volume.abs() <= 1e-12) {
        return Err("Mesh has zero enclosed volume".into());
    }
    // Mixed winding is valid for cavities, but not for disconnected outer shells.
    if shells.values().any(|(v, _)| *v < 0.0) && shells.values().any(|(v, _)| *v > 0.0) {
        let mut orientation = None;
        for (id, (volume, faces)) in &shells {
            let point = std::array::from_fn(|axis| {
                (faces[0][axis] as f64 + faces[0][axis + 3] as f64 + faces[0][axis + 6] as f64)
                    / 3.0
            });
            let depth = shells
                .iter()
                .filter(|(other, (_, shell))| other != &id && shell_contains(shell, point))
                .count();
            let outward = (volume > &0.0) ^ (depth % 2 != 0);
            if orientation.is_some_and(|expected| expected != outward) {
                return Err("Mesh shells have inconsistent orientation; repair the mesh".into());
            }
            orientation = Some(outward);
        }
    }
    let volume: f64 = shells.values().map(|(volume, _)| volume).sum();
    Ok(volume.abs())
}

pub fn mesh_components(triangles: &[Triangle]) -> Vec<usize> {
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
    components: &'a [usize],
}

impl<'a> XYIndex<'a> {
    fn new(triangles: &'a [Triangle], components: &'a [usize], cell_mm: f64) -> Self {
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
            components,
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

    fn segment_crosses_surface(&self, a: [f64; 2], b: [f64; 2], z: f64, component: usize) -> bool {
        let cross = |a: [f64; 2], b: [f64; 2]| a[0] * b[1] - a[1] * b[0];
        let subtract = |a: [f64; 2], b: [f64; 2]| [a[0] - b[0], a[1] - b[1]];
        let direction = subtract(b, a);
        let min = [a[0].min(b[0]), a[1].min(b[1])];
        let max = [a[0].max(b[0]), a[1].max(b[1])];
        let mut cuts = vec![0.0, 1.0];
        for y in (min[1] / self.cell_mm).floor() as i32..=(max[1] / self.cell_mm).floor() as i32 {
            for x in (min[0] / self.cell_mm).floor() as i32..=(max[0] / self.cell_mm).floor() as i32 {
                for &id in self.cells.get(&(x, y)).into_iter().flatten() {
                    let t = &self.triangles[id];
                    if z < t.z_min as f64 || z > t.z_max as f64 {
                        continue;
                    }
                    let vertices = [&t.a, &t.b, &t.c].map(|p| [p.x as f64, p.y as f64, p.z as f64]);
                    if (0..2).any(|axis| vertices.iter().all(|v| v[axis] < min[axis])
                        || vertices.iter().all(|v| v[axis] > max[axis])) {
                        continue;
                    }
                    let mut points = Vec::with_capacity(2);
                    for (u, v) in [(vertices[0], vertices[1]), (vertices[1], vertices[2]), (vertices[2], vertices[0])] {
                        if (u[2] - z).abs() < 1e-9 || (v[2] - z).abs() < 1e-9 {
                            return true;
                        }
                        if (u[2] < z) != (v[2] < z) {
                            let fraction = (z - u[2]) / (v[2] - u[2]);
                            points.push([u[0] + fraction * (v[0] - u[0]), u[1] + fraction * (v[1] - u[1])]);
                        }
                    }
                    if points.len() != 2 {
                        continue;
                    }
                    let edge = subtract(points[1], points[0]);
                    let relative = subtract(points[0], a);
                    let determinant = cross(direction, edge);
                    if determinant.abs() < 1e-12 {
                        if cross(relative, direction).abs() < 1e-12 {
                            return true;
                        }
                        continue;
                    }
                    let along = cross(relative, edge) / determinant;
                    let across = cross(relative, direction) / determinant;
                    if (0.0..=1.0).contains(&along) && (0.0..=1.0).contains(&across) {
                        cuts.push(along);
                    }
                }
            }
        }
        cuts.sort_by(f64::total_cmp);
        cuts.dedup();
        // Overlapping shells may cross the segment without leaving the solid union.
        cuts.windows(2).any(|interval| {
            let t = (interval[0] + interval[1]) / 2.0;
            !self.intersections(a[0] + t * direction[0], a[1] + t * direction[1])
                .is_some_and(|crossings| crossings.chunks_exact(2).any(|solid| {
                    solid[0].1 == component && solid[0].0 <= z && z < solid[1].0
                }))
        })
    }

    fn obstructs(&self, column: &Column, settings: &Settings) -> bool {
        let radius = settings.support_base_diameter_mm / 2.0;
        let mut neighbors = Vec::new();
        for y in ((column.y.min(column.tip_y).min(column.base_y) - radius) / self.cell_mm).floor()
            as i32
            ..=((column.y.max(column.tip_y).max(column.base_y) + radius) / self.cell_mm).floor()
                as i32
        {
            for x in ((column.x.min(column.tip_x).min(column.base_x) - radius) / self.cell_mm)
                .floor() as i32
                ..=((column.x.max(column.tip_x).max(column.base_x) + radius) / self.cell_mm).floor()
                    as i32
            {
                neighbors.extend(self.cells.get(&(x, y)).into_iter().flatten().copied());
            }
        }
        neighbors.sort_unstable();
        neighbors.dedup();
        // Allow contact penetration by one tip radius at each model-facing end.
        let contact = settings.support_tip_diameter_mm / 2.0;
        let bottom = column.bottom + if column.bottom > 1e-5 { contact } else { 0.0 };
        let top = column.top - contact;
        for (z0, z1, d0, d1) in column.sections(settings) {
            let (lower, upper) = (z0.max(bottom), z1.min(top));
            if lower >= upper {
                continue;
            }
            let slope = (d1 - d0) / (2.0 * (z1 - z0));
            let (x0, y0) = column.center(z0, settings);
            let (x1, y1) = column.center(z1, settings);
            let radius = d0.max(d1) / 2.0;
            let (min_x, max_x) = (x0.min(x1) - radius, x0.max(x1) + radius);
            let (min_y, max_y) = (y0.min(y1) - radius, y0.max(y1) + radius);
            let mut planes = vec![[0.0, 0.0, -1.0, lower], [0.0, 0.0, 1.0, -upper]];
            // Match the 32-sided mesh written by append_mesh.
            let inset = (std::f64::consts::PI / 32.0).cos();
            for side in 0..32 {
                let angle = (side as f64 + 0.5) * std::f64::consts::TAU / 32.0;
                let (ny, nx) = angle.sin_cos();
                let plane_slope =
                    slope * inset + nx * (x1 - x0) / (z1 - z0) + ny * (y1 - y0) / (z1 - z0);
                planes.push([
                    nx,
                    ny,
                    -plane_slope,
                    -nx * x0 - ny * y0 - inset * d0 / 2.0 + plane_slope * z0,
                ]);
            }
            for &id in &neighbors {
                let triangle = &self.triangles[id];
                if triangle.z_max as f64 <= lower || triangle.z_min as f64 >= upper {
                    continue;
                }
                let vertices = [&triangle.a, &triangle.b, &triangle.c];
                if vertices.iter().all(|p| (p.x as f64) < min_x)
                    || vertices.iter().all(|p| (p.x as f64) > max_x)
                    || vertices.iter().all(|p| (p.y as f64) < min_y)
                    || vertices.iter().all(|p| (p.y as f64) > max_y)
                {
                    continue;
                }
                let mut polygon: Vec<[f64; 3]> = vertices
                    .into_iter()
                    .map(|p| [p.x as f64, p.y as f64, p.z as f64])
                    .collect();
                for plane in &planes {
                    let distance = |p: [f64; 3]| {
                        p[0] * plane[0] + p[1] * plane[1] + p[2] * plane[2] + plane[3] + 1e-6
                    };
                    let mut clipped = Vec::new();
                    let mut previous = *polygon.last().unwrap();
                    let mut previous_distance = distance(previous);
                    for current in polygon {
                        let current_distance = distance(current);
                        if (previous_distance <= 0.0) != (current_distance <= 0.0) {
                            let t = previous_distance / (previous_distance - current_distance);
                            clipped.push(std::array::from_fn(|axis| {
                                previous[axis] + t * (current[axis] - previous[axis])
                            }));
                        }
                        if current_distance <= 0.0 {
                            clipped.push(current);
                        }
                        previous = current;
                        previous_distance = current_distance;
                    }
                    polygon = clipped;
                    if polygon.is_empty() {
                        break;
                    }
                }
                if !polygon.is_empty() {
                    return true;
                }
            }
        }
        false
    }

    fn route_column(&self, contact: Column, settings: &Settings) -> Option<Column> {
        for distance_step in 1..=4 {
            let distance = settings.support_head_height_mm * distance_step as f64 / 4.0;
            for direction in 0..16 {
                let angle = direction as f64 * std::f64::consts::TAU / 16.0;
                let x = contact.tip_x + distance * angle.cos();
                let y = contact.tip_y + distance * angle.sin();
                let radius = settings.support_base_diameter_mm / 2.0;
                if x.abs() + radius > settings.build_width_mm / 2.0
                    || y.abs() + radius > settings.build_depth_mm / 2.0
                {
                    continue;
                }
                let Some(crossings) = self.intersections(x, y) else {
                    continue;
                };
                let mut gaps = Vec::new();
                let mut lower = 0.0;
                for solid in crossings.chunks_exact(2) {
                    gaps.push((lower, solid[0].0));
                    lower = solid[1].0;
                }
                gaps.push((lower, f64::INFINITY));
                for (bottom, upper) in gaps.into_iter().rev() {
                    let height = contact.top - bottom;
                    if height <= settings.layer_height_mm + 1e-5 {
                        continue;
                    }
                    let head = settings.support_head_height_mm.min(height / 3.0);
                    if distance > head + 1e-6 || contact.top - head > upper + 1e-6 {
                        continue;
                    }
                    let column = Column {
                        x,
                        y,
                        base_x: x,
                        base_y: y,
                        bottom,
                        ..contact
                    };
                    if !self.obstructs(&column, settings) {
                        return Some(column);
                    }
                }
                let height = contact.top - contact.bottom;
                let base = settings.support_base_height_mm.min(height / 3.0);
                let head = settings.support_head_height_mm.min(height / 3.0);
                if distance <= base.min(head) + 1e-6 {
                    let column = Column { x, y, ..contact };
                    if !self.obstructs(&column, settings) {
                        return Some(column);
                    }
                }
            }
        }
        None
    }

    fn route_nearby(&self, contact: Column, settings: &Settings, px: f64) -> Option<Column> {
        let step = settings.layer_height_mm;
        let layer = (contact.top / step + 1e-7).floor();
        let z = ((contact.top / step - 0.5 - 1e-7).ceil() + 0.5) * step;
        for dy in -2..=2 {
            for dx in -2..=2 {
                let x = contact.x + dx as f64 * px / 5.0;
                let y = contact.y + dy as f64 * px / 5.0;
                let Some(crossings) = self.intersections(x, y) else {
                    continue;
                };
                let mut bottom = 0.0;
                for solid in crossings.chunks_exact(2) {
                    let top = solid[0].0;
                    if solid[0].1 == contact.component
                        && (top / step + 1e-7).floor() == layer
                        && top - bottom > step + 1e-5
                        && top <= z && z < solid[1].0
                        && !self.segment_crosses_surface([contact.x, contact.y], [x, y], z, contact.component)
                    {
                        let candidate = Column {
                            x, y, base_x: x, base_y: y, tip_x: x, tip_y: y,
                            bottom, top, component: contact.component,
                        };
                        if !self.obstructs(&candidate, settings) {
                            return Some(candidate);
                        }
                        if let Some(column) = self.route_column(candidate, settings) {
                            return Some(column);
                        }
                    }
                    bottom = solid[1].0;
                }
            }
        }
        None
    }
}

#[derive(Clone, Copy)]
struct Column {
    x: f64,
    y: f64,
    base_x: f64,
    base_y: f64,
    tip_x: f64,
    tip_y: f64,
    bottom: f64,
    top: f64,
    component: usize,
}

fn frustum_volume(z0: f64, z1: f64, d0: f64, d1: f64) -> f64 {
    std::f64::consts::PI * (z1 - z0) * (d0 * d0 + d0 * d1 + d1 * d1) / 12.0
}

impl Column {
    fn center(&self, z: f64, settings: &Settings) -> (f64, f64) {
        let base = settings
            .support_base_height_mm
            .min((self.top - self.bottom) / 3.0);
        if z < self.bottom + base {
            let ratio = ((z - self.bottom) / base).clamp(0.0, 1.0);
            return (
                self.base_x + ratio * (self.x - self.base_x),
                self.base_y + ratio * (self.y - self.base_y),
            );
        }
        let head = settings
            .support_head_height_mm
            .min((self.top - self.bottom) / 3.0);
        let ratio = ((z - (self.top - head)) / head).clamp(0.0, 1.0);
        (
            self.x + ratio * (self.tip_x - self.x),
            self.y + ratio * (self.tip_y - self.y),
        )
    }

    fn max_offset(&self) -> f64 {
        (self.x - self.tip_x)
            .hypot(self.y - self.tip_y)
            .max((self.x - self.base_x).hypot(self.y - self.base_y))
    }

    fn sections(&self, settings: &Settings) -> [(f64, f64, f64, f64); 3] {
        let height = self.top - self.bottom;
        let base_h = settings.support_base_height_mm.min(height / 3.0);
        let head_h = settings.support_head_height_mm.min(height / 3.0);
        let pillar = if self.bottom <= 1e-5 {
            settings.support_pillar_diameter_mm
        } else {
            // Short bridges cannot fit full-length contact tapers. Preserve
            // their taper angle instead of widening a tiny gap to the nominal shaft.
            let scale = (head_h / settings.support_head_height_mm)
                .min(base_h / settings.support_base_height_mm);
            settings.support_tip_diameter_mm
                + (settings.support_pillar_diameter_mm - settings.support_tip_diameter_mm) * scale
        };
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

    fn circle(&self, z: f64, settings: &Settings) -> Circle {
        let radius = self
            .sections(settings)
            .into_iter()
            .find(|&(a, b, _, _)| a <= z && z <= b)
            .map_or(0.0, |(a, b, c, d)| (c + (d - c) * (z - a) / (b - a)) / 2.0);
        Circle {
            x: self.center(z, settings).0,
            y: self.center(z, settings).1,
            radius,
        }
    }

    fn max_radius(&self, lower: f64, upper: f64, settings: &Settings) -> f64 {
        self.sections(settings)
            .into_iter()
            .filter(|&(a, b, _, _)| a < upper && lower < b)
            .flat_map(|(a, b, c, d)| {
                [lower.clamp(a, b), upper.clamp(a, b)]
                    .map(|z| (c + (d - c) * (z - a) / (b - a)) / 2.0)
            })
            .fold(0.0, f64::max)
    }

    fn append_mesh(&self, flat: &mut Vec<f32>, settings: &Settings) {
        let sides = 32;
        for (section, (z0, z1, d0, d1)) in self.sections(settings).into_iter().enumerate() {
            for i in 0..sides {
                let a = i as f64 * std::f64::consts::TAU / sides as f64;
                let b = ((i + 1) % sides) as f64 * std::f64::consts::TAU / sides as f64;
                let point = |angle: f64, z: f64, diameter: f64| {
                    let (x, y) = self.center(z, settings);
                    [
                        (x + angle.cos() * diameter / 2.0) as f32,
                        (y + angle.sin() * diameter / 2.0) as f32,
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
                    for p in [[self.base_x as f32, self.base_y as f32, z0 as f32], p1, p0] {
                        flat.extend(p);
                    }
                }
                if section == 2 {
                    for p in [[self.tip_x as f32, self.tip_y as f32, z1 as f32], p3, p2] {
                        flat.extend(p);
                    }
                }
            }
        }
    }
}

#[derive(Clone, Copy, PartialEq)]
struct Circle {
    x: f64,
    y: f64,
    radius: f64,
}

impl Circle {
    // Green's theorem on exposed arcs counts the union, including triple overlaps.
    fn exposed_area(&self, id: usize, neighbors: impl Iterator<Item = (usize, Circle)>) -> f64 {
        let tau = std::f64::consts::TAU;
        let mut covered = Vec::new();
        for (other_id, other) in neighbors {
            let dx = other.x - self.x;
            let dy = other.y - self.y;
            let distance = dx.hypot(dy);
            if other.radius == 0.0 || distance >= self.radius + other.radius {
                continue;
            }
            if distance <= (self.radius - other.radius).abs() {
                if self.radius < other.radius || (self.radius == other.radius && id > other_id) {
                    return 0.0;
                }
                continue;
            }
            let half = ((distance * distance + self.radius * self.radius
                - other.radius * other.radius)
                / (2.0 * distance * self.radius))
                .clamp(-1.0, 1.0)
                .acos();
            let start = (dy.atan2(dx) - half).rem_euclid(tau);
            let end = start + 2.0 * half;
            covered.push((start, end.min(tau)));
            if end > tau {
                covered.push((0.0, end - tau));
            }
        }
        covered.sort_by(|a, b| a.0.total_cmp(&b.0));
        let arc_area = |a: f64, b: f64| {
            self.radius
                * (self.radius * (b - a)
                    + self.x * (b.sin() - a.sin())
                    + self.y * (a.cos() - b.cos()))
                / 2.0
        };
        let mut end = 0.0_f64;
        let mut area = 0.0;
        for (a, b) in covered {
            if a > end {
                area += arc_area(end, a);
            }
            end = end.max(b);
        }
        area + arc_area(end, tau)
    }
}

fn integrate(
    f: &impl Fn(f64) -> f64,
    a: f64,
    b: f64,
    values: [f64; 3],
    tolerance: f64,
    depth: u32,
) -> f64 {
    let [fa, fm, fb] = values;
    let mid = (a + b) / 2.0;
    let left_mid = f((a + mid) / 2.0);
    let right_mid = f((mid + b) / 2.0);
    let whole = (b - a) * (fa + 4.0 * fm + fb) / 6.0;
    let split = (b - a) * (fa + 4.0 * left_mid + 2.0 * fm + 4.0 * right_mid + fb) / 12.0;
    if depth == 0 || (split - whole).abs() <= 15.0 * tolerance {
        return split + (split - whole) / 15.0;
    }
    integrate(f, a, mid, [fa, left_mid, fm], tolerance / 2.0, depth - 1)
        + integrate(f, mid, b, [fm, right_mid, fb], tolerance / 2.0, depth - 1)
}

fn support_volume(columns: &[Column], settings: &Settings) -> f64 {
    let cell_size = settings.support_base_diameter_mm
        + 2.0
            * settings
                .support_head_height_mm
                .max(settings.support_base_height_mm);
    let mut cells: HashMap<(i32, i32), Vec<usize>> = HashMap::new();
    let mut neighbors = vec![Vec::new(); columns.len()];
    for (id, column) in columns.iter().enumerate() {
        let cell = (
            (column.x / cell_size).floor() as i32,
            (column.y / cell_size).floor() as i32,
        );
        for dy in -1..=1 {
            for dx in -1..=1 {
                for &other_id in cells.get(&(cell.0 + dx, cell.1 + dy)).into_iter().flatten() {
                    let other = columns[other_id];
                    if (column.x - other.x).hypot(column.y - other.y) < cell_size
                        && column.bottom < other.top
                        && other.bottom < column.top
                    {
                        neighbors[id].push(other_id);
                        neighbors[other_id].push(id);
                    }
                }
            }
        }
        cells.entry(cell).or_default().push(id);
    }
    let mut volumes = vec![0.0; columns.len()];
    let chunk_size = columns.len().div_ceil(settings.threads as usize).max(1);
    std::thread::scope(|scope| {
        for (chunk_id, chunk) in volumes.chunks_mut(chunk_size).enumerate() {
            let neighbors = &neighbors;
            scope.spawn(move || {
                for (offset, volume) in chunk.iter_mut().enumerate() {
                    let id = chunk_id * chunk_size + offset;
                    *volume = support_column_volume(id, columns, &neighbors[id], settings);
                }
            });
        }
    });
    volumes.into_iter().sum()
}

fn support_column_volume(
    id: usize,
    columns: &[Column],
    neighbors: &[usize],
    settings: &Settings,
) -> f64 {
    let column = &columns[id];
    if neighbors.is_empty() {
        return column.volume(settings);
    }
    column
        .sections(settings)
        .into_iter()
        .map(|(lower, upper, d0, d1)| {
            let nearby: Vec<_> = neighbors
                .iter()
                .copied()
                .filter(|&other| {
                    let distance = (column.x - columns[other].x).hypot(column.y - columns[other].y);
                    let offset = column.max_offset() + columns[other].max_offset();
                    distance - offset
                        < d0.max(d1) / 2.0 + columns[other].max_radius(lower, upper, settings)
                })
                .collect();
            if nearby.is_empty() {
                return frustum_volume(lower, upper, d0, d1);
            }
            let mut breaks = vec![lower, upper];
            for &other in &nearby {
                for (a, b, _, _) in columns[other].sections(settings) {
                    breaks.extend([a, b].into_iter().filter(|&z| lower < z && z < upper));
                }
            }
            breaks.sort_by(f64::total_cmp);
            breaks.dedup();
            breaks
                .windows(2)
                .map(|range| {
                    let (a, b) = (range[0], range[1]);
                    // Sample inside each interval: caps can change the area discontinuously.
                    let epsilon = (b - a) * 1e-8;
                    let area = |z: f64| {
                        let z = z.clamp(a + epsilon, b - epsilon);
                        column.circle(z, settings).exposed_area(
                            id,
                            nearby
                                .iter()
                                .map(|&other| (other, columns[other].circle(z, settings))),
                        )
                    };
                    if d0 == d1
                        && column.circle(a + epsilon, settings)
                            == column.circle(b - epsilon, settings)
                        && nearby.iter().all(|&other| {
                            columns[other].circle(a + epsilon, settings)
                                == columns[other].circle(b - epsilon, settings)
                        })
                    {
                        return area(a) * (b - a);
                    }
                    integrate(
                        &area,
                        a,
                        b,
                        [area(a), area((a + b) / 2.0), area(b)],
                        1e-5,
                        12,
                    )
                })
                .sum::<f64>()
        })
        .sum::<f64>()
}

struct ProjectedContact {
    col: i32,
    row: usize,
    column: Column,
}

#[derive(Clone, Copy)]
struct SolidInterval {
    lower: f64,
    upper: f64,
    component: usize,
}

struct SupportProjection {
    width: i32,
    height: usize,
    contacts_by_layer: BTreeMap<u32, HashMap<(i32, usize), Column>>,
    solids: Vec<Vec<SolidInterval>>,
    missed_components: HashSet<usize>,
    anchored: bool,
}

impl SupportProjection {
    fn continues_from_previous_layer(
        &self,
        island: &SupportIsland,
        contacts: &HashMap<(i32, usize), Column>,
        step: f64,
    ) -> bool {
        let component = contacts[&island.pixels[0]].component;
        let mut seeds_by_layer: BTreeMap<u32, HashSet<usize>> = BTreeMap::new();
        for &(col, row) in &island.pixels {
            let top = contacts[&(col, row)].top;
            let layer = (top / step - 0.5 - 1e-7).ceil().max(0.0) as u32;
            seeds_by_layer
                .entry(layer)
                .or_default()
                .insert(row * self.width as usize + col as usize);
        }
        for (layer, seeds) in seeds_by_layer {
            let z = (layer as f64 + 0.5) * step;
            let mut current = vec![0; self.solids.len()];
            let mut previous = vec![0; self.solids.len()];
            for (pixel, intervals) in self.solids.iter().enumerate() {
                for interval in intervals
                    .iter()
                    .filter(|interval| interval.component == component)
                {
                    current[pixel] |= u8::from(interval.lower <= z && z < interval.upper);
                    previous[pixel] |=
                        u8::from(interval.lower <= z - step && z - step < interval.upper);
                }
            }
            if seeds.iter().any(|&pixel| current[pixel] == 0) {
                return false;
            }
            let mask = rle_encode(&current, self.width, self.height as i32);
            let (labels, _) = rle_label_components(&mask, Connectivity::Four);
            let mut attached = HashSet::new();
            let mut required = HashSet::new();
            for (row, runs) in labels.rows.iter().enumerate() {
                for run in runs {
                    let start = row * self.width as usize + run.start as usize;
                    let end = start + run.length as usize;
                    if previous[start..end].iter().any(|&pixel| pixel != 0) {
                        attached.insert(run.id);
                    }
                    if (start..end).any(|pixel| seeds.contains(&pixel)) {
                        required.insert(run.id);
                    }
                }
            }
            if !required.is_subset(&attached) {
                return false;
            }
        }
        true
    }

    fn continues_between_samples(
        &self,
        island: &SupportIsland,
        contacts: &HashMap<(i32, usize), Column>,
        step: f64,
        px: f64,
        index: &XYIndex<'_>,
    ) -> bool {
        let spacing = px / 4.0;
        'pixels: for pixel in &island.pixels {
            let contact = contacts[pixel];
            let layer = (contact.top / step - 0.5 - 1e-7).ceil().max(0.0);
            let z = (layer + 0.5) * step;
            let point = |(x, y): (i32, i32)| {
                [contact.x + x as f64 * spacing, contact.y + y as f64 * spacing]
            };
            let mut parents = HashMap::from([((0, 0), None)]);
            let mut queue = VecDeque::from([(0, 0)]);
            while let Some(position) = queue.pop_front() {
                let [x, y] = point(position);
                let Some(crossings) = index.intersections(x, y) else {
                    continue;
                };
                let occupied = |height| crossings.chunks_exact(2).any(|solid| {
                    solid[0].1 == contact.component && solid[0].0 <= height && height < solid[1].0
                });
                if !occupied(z) {
                    continue;
                }
                if occupied(z - step) {
                    let mut child = position;
                    let mut connected = true;
                    while let Some(parent) = parents[&child] {
                        if index.segment_crosses_surface(point(child), point(parent), z, contact.component) {
                            connected = false;
                            break;
                        }
                        child = parent;
                    }
                    if connected {
                        continue 'pixels;
                    }
                }
                for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
                    let next = (position.0 + dx, position.1 + dy);
                    if next.0.abs() <= 16 && next.1.abs() <= 16 && !parents.contains_key(&next) {
                        parents.insert(next, Some(position));
                        queue.push_back(next);
                    }
                }
            }
            return false;
        }
        true
    }
}

#[derive(Debug)]
pub enum DragonfruitError {
    ScanTooLarge(String),
    AmbiguousGeometry(String),
    ProjectionWorker(String),
    MissedComponent(String),
    LimitExceeded(String),
    Collision(String),
    NoContacts(String),
    BuildPlateExceeded(String),
    InvalidSettings(String),
    ModelRead(String),
    InvalidGeometry(String),
    ModelWrite(String),
    ArchiveWrite(String),
    Serialization(String),
}

fn project_contacts(
    triangles: &[Triangle],
    components: &[usize],
    settings: &Settings,
    index: &XYIndex<'_>,
    px: f64,
    anchor: Option<[f64; 2]>,
) -> Result<SupportProjection, DragonfruitError> {
    let bbox = compute_bbox(triangles);
    let target_components: HashSet<_> = components.iter().copied().collect();
    let step = settings.layer_height_mm;
    let width = ((bbox.max_x as f64 - bbox.min_x as f64) / px)
        .ceil()
        .max(1.0);
    let height = ((bbox.max_y as f64 - bbox.min_y as f64) / px)
        .ceil()
        .max(1.0);
    // The projection allocates one interval list per XY pixel, not one per layer.
    if width * height * std::mem::size_of::<Vec<SolidInterval>>() as f64
        > MAX_PROJECTION_HEADER_BYTES as f64
    {
        return Err(DragonfruitError::ScanTooLarge("Support scan is too large; increase scan_pixel_size_mm".into()));
    }
    let (offset_x, offset_y) = anchor.map_or((0.5, 0.5), |[x, y]| {
        (
            ((x - bbox.min_x as f64) / px).fract(),
            ((bbox.max_y as f64 - y) / px).fract(),
        )
    });
    let (width, height) = (width as i32, height as usize);
    let projected = std::thread::scope(|scope| {
        let mut workers = Vec::new();
        let rows_per_worker = height.div_ceil(settings.threads as usize);
        for start_row in (0..height).step_by(rows_per_worker) {
            let target_components = &target_components;
            workers.push(scope.spawn(move || -> Result<_, DragonfruitError> {
                let mut contacts = Vec::new();
                let mut seen = HashSet::new();
                let mut solids = Vec::new();
                for row in start_row..(start_row + rows_per_worker).min(height) {
                    for col in 0..width {
                        let grid_x = bbox.min_x as f64 + (col as f64 + offset_x) * px;
                        let grid_y = bbox.max_y as f64 - (row as f64 + offset_y) * px;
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
                            .ok_or_else(|| DragonfruitError::AmbiguousGeometry(format!("Ambiguous solid intervals near ({grid_x}, {grid_y}); repair the mesh")))?;
                        seen.extend(crossings.iter().map(|hit| hit.1));
                        if !crossings.is_empty() {
                            let intervals: Vec<_> = crossings.chunks_exact(2).map(|pair| SolidInterval {
                                lower: pair[0].0, upper: pair[1].0, component: pair[0].1,
                            }).collect();
                            solids.push((row * width as usize + col as usize, intervals));
                        }
                        let mut bottom = 0.0;
                        for solid in crossings.chunks_exact(2) {
                            let (top, component) = solid[0];
                            let first_slice_z = ((top / step - 0.5 - 1e-7).ceil() + 0.5) * step;
                            if target_components.contains(&component) && top - bottom > step + 1e-5 && first_slice_z < solid[1].0 {
                                contacts.push(ProjectedContact {
                                    col,
                                    row,
                                    column: Column {
                                        x,
                                        y,
                                        base_x: x,
                                        base_y: y,
                                        tip_x: x,
                                        tip_y: y,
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
                Ok((contacts, seen, solids))
            }));
        }
        let mut contacts = Vec::new();
        let mut seen = HashSet::new();
        let mut solids = vec![Vec::new(); width as usize * height];
        for worker in workers {
            let (hits, components, intervals) = worker
                .join()
                .map_err(|_| DragonfruitError::ProjectionWorker("Support projection worker failed".into()))??;
            contacts.extend(hits);
            seen.extend(components);
            for (pixel, intervals) in intervals {
                solids[pixel] = intervals;
            }
        }
        let missed = target_components.difference(&seen).copied().collect();
        Ok::<_, DragonfruitError>((contacts, solids, missed))
    })?;
    let mut contacts_by_layer: BTreeMap<u32, HashMap<(i32, usize), Column>> = BTreeMap::new();
    for contact in projected.0 {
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
        solids: projected.1,
        missed_components: projected.2,
        anchored: anchor.is_some(),
    })
}

struct SupportIsland {
    pixels: Vec<(i32, usize)>,
    new_island: bool,
}

fn support_candidates(
    projection: &SupportProjection,
    contacts: &HashMap<(i32, usize), Column>,
    previous: &HashMap<(i32, i32, usize), f64>,
    step: f64,
    lattice: i32,
    phase: i32,
    index: &XYIndex<'_>,
) -> Vec<SupportIsland> {
    let mut pixels = vec![0; projection.width as usize * projection.height];
    for &(col, row) in contacts.keys() {
        pixels[row * projection.width as usize + col as usize] = 1;
    }
    if projection.anchored {
        for (&(col, row), contact) in contacts {
            for dx in [-1, 1] {
                let next_col = col + dx;
                if next_col < 0 || next_col >= projection.width || row + 1 >= projection.height {
                    continue;
                }
                let Some(next) = contacts.get(&(next_col, row + 1)) else {
                    continue;
                };
                if contact.component != next.component {
                    continue;
                }
                let z = ((contact.top.max(next.top) / step - 0.5 - 1e-7).ceil() + 0.5) * step;
                let x = (contact.x + next.x) / 2.0;
                let y = (contact.y + next.y) / 2.0;
                let jitter =
                    2e-5_f64.min((contact.x - next.x).hypot(contact.y - next.y) / 100.0);
                let connected = [
                    (0.0, 0.0),
                    (jitter, jitter / 2.0),
                    (-jitter, jitter / 2.0),
                    (jitter / 2.0, -jitter),
                ]
                .into_iter()
                .find_map(|(dx, dy)| index.intersections(x + dx, y + dy))
                .is_some_and(|crossings| {
                    crossings.chunks_exact(2).any(|solid| {
                        solid[0].1 == contact.component && solid[0].0 <= z && z < solid[1].0
                    })
                });
                if connected {
                    pixels[row * projection.width as usize + next_col as usize] = 1;
                }
            }
        }
    }
    let mask = rle_encode(&pixels, projection.width, projection.height as i32);
    let (labels, _) = rle_label_components(&mask, Connectivity::Four);
    let mut islands: BTreeMap<_, Vec<_>> = BTreeMap::new();
    for (row, runs) in labels.rows.iter().enumerate() {
        for run in runs {
            for col in run.start..run.start + run.length {
                if let Some(contact) = contacts.get(&(col, row)) {
                    islands
                        .entry((run.id, contact.component))
                        .or_default()
                        .push((col, row));
                }
            }
        }
    }
    let mut candidates = Vec::new();
    for ((_, component), mut pixels) in islands {
        let new_island = !pixels.iter().any(|&(col, row)| {
            let bottom = contacts[&(col, row)].bottom;
            [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
                .iter()
                .any(|&(dx, dy)| {
                    previous
                        .get(&(col + dx, row as i32 + dy, component))
                        .is_some_and(|old_bottom| (old_bottom - bottom).abs() < step * 2.0)
                })
        });
        pixels.sort_by_key(|&(col, row)| {
            (
                !(row as i32 % lattice == phase && col.rem_euclid(lattice) == phase),
                row,
                col,
            )
        });
        candidates.push(SupportIsland { pixels, new_island });
    }
    candidates
}

fn generate_supports(
    triangles: &[Triangle],
    components: &[usize],
    settings: &Settings,
) -> Result<Vec<Column>, DragonfruitError> {
    let bbox = compute_bbox(triangles);
    let index = XYIndex::new(
        triangles,
        components,
        2.0_f64.max((bbox.max_x - bbox.min_x) as f64 / 64.0),
    );
    let px = settings.scan_pixel_size_mm;
    let projection = project_contacts(triangles, components, settings, &index, px, None)?;
    let mut projections = Vec::new();
    let mut missed_triangles: BTreeMap<usize, Vec<Triangle>> = BTreeMap::new();
    for (triangle, &component) in triangles.iter().zip(components) {
        if projection.missed_components.contains(&component) {
            missed_triangles.entry(component).or_default().push(*triangle);
        }
    }
    for (component, local_triangles) in missed_triangles {
        let local_components = vec![component; local_triangles.len()];
        let anchor = local_triangles
            .iter()
            .filter_map(|triangle| {
                let (ax, ay) = (triangle.a.x as f64, triangle.a.y as f64);
                let (bx, by) = (triangle.b.x as f64, triangle.b.y as f64);
                let (cx, cy) = (triangle.c.x as f64, triangle.c.y as f64);
                let area = ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)).abs();
                (area > 1e-15)
                    .then_some((area, [(ax + bx + cx) / 3.0, (ay + by + cy) / 3.0]))
            })
            .max_by(|a, b| a.0.total_cmp(&b.0))
            .map(|(_, point)| point);
        let mut local_px = px;
        let mut local_projection = None;
        loop {
            let candidate = project_contacts(
                &local_triangles,
                &local_components,
                settings,
                &index,
                local_px,
                anchor,
            )?;
            if candidate.missed_components.is_empty() {
                local_projection = Some(candidate);
                break;
            }
            if local_px <= 1.0 / WELD_SCALE {
                break;
            }
            local_px = (local_px / 2.0).max(1.0 / WELD_SCALE);
        }
        projections.push((local_projection.ok_or_else(|| DragonfruitError::MissedComponent(
            "Support scan missed a mesh component; use a finer scan_pixel_size_mm".into(),
        ))?, local_px));
    }
    projections.insert(0, (projection, px));
    let step = settings.layer_height_mm;
    let spacing = settings.support_spacing_mm;
    let mut columns: Vec<Column> = Vec::new();
    let mut covered: HashMap<(i32, i32), Vec<usize>> = HashMap::new();
    for (projection, px) in projections {
        let lattice = (spacing / px).ceil().max(1.0) as i32;
        let phase = ((settings.support_tip_diameter_mm / (2.0 * px)).ceil() as i32).min(lattice - 1);
        let mut previous = HashMap::new();
        for contacts in projection.contacts_by_layer.values() {
            for island in support_candidates(
                &projection,
                contacts,
                &previous,
                step,
                lattice,
                phase,
                &index,
            ) {
                let origin = contacts[&island.pixels[0]];
                let mut supported = !island.new_island;
                for &(col, row) in &island.pixels {
                    let on_lattice = row as i32 % lattice == phase && col.rem_euclid(lattice) == phase;
                    if supported && !on_lattice && !projection.anchored {
                        continue;
                    }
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
                                        && (old.tip_x - p.tip_x).hypot(old.tip_y - p.tip_y)
                                            < spacing - 1e-6
                                })
                        })
                    });
                    if (!supported || !duplicate) && !index.obstructs(&p, settings) {
                        if columns.len() >= 20_000 {
                            return Err(DragonfruitError::LimitExceeded(
                                "More than 20000 supports required; adjust support spacing".into()
                            ));
                        }
                        covered.entry(cell).or_default().push(columns.len());
                        columns.push(p);
                        supported = true;
                    }
                }
                // A new underside patch can belong to a slice already attached to
                // the previous layer; it is not necessarily a newly floating island.
                if !supported && !projection.continues_from_previous_layer(&island, contacts, step) {
                    let routed = island
                        .pixels
                        .iter()
                        .find_map(|pixel| index.route_column(contacts[pixel], settings));
                    if routed.is_none()
                        && projection.continues_between_samples(&island, contacts, step, px, &index)
                    {
                        continue;
                    }
                    let routed = routed.or_else(|| island.pixels.iter().find_map(|pixel| {
                        index.route_nearby(contacts[pixel], settings, px)
                    }));
                    if let Some(column) = routed {
                        if columns.len() >= 20_000 {
                            return Err(DragonfruitError::LimitExceeded(
                                "More than 20000 supports required; adjust support spacing".into()
                            ));
                        }
                        let cell = (
                            (column.tip_x / spacing).floor() as i32,
                            (column.tip_y / spacing).floor() as i32,
                        );
                        covered.entry(cell).or_default().push(columns.len());
                        columns.push(column);
                    } else {
                        return Err(DragonfruitError::Collision(format!("No collision-free column can support an island near ({:.3}, {:.3}, {:.3}), spanning Z {:.3}..{:.3}; change orientation or support dimensions",
                            origin.x, origin.y, origin.top, origin.bottom, origin.top)));
                    }
                }
            }
            previous.extend(
                contacts
                    .iter()
                    .map(|(&(col, row), p)| ((col, row as i32, p.component), p.bottom)),
            );
        }
    }
    if columns.is_empty() {
        return Err(DragonfruitError::NoContacts("Support scan found no contacts; use a finer scan_pixel_size_mm".into()));
    }
    Ok(columns)
}

pub fn load_inputs(inputs: &[PathBuf], settings: &Settings) -> Result<Vec<f32>, String> {
    let mut scene = Vec::new();
    let (mut x, mut y, mut row_depth) = (0.0_f64, 0.0_f64, 0.0_f64);
    let margin = if settings.auto_supports {
        settings.support_base_diameter_mm
    } else {
        0.0
    };
    for input in inputs {
        let mut flat = if input
            .extension()
            .and_then(|x| x.to_str())
            .is_some_and(|x| x.eq_ignore_ascii_case("bin"))
        {
            read_positions_bin(input)?
        } else {
            load_binary_stl(input)?
        };
        if flat.is_empty() || flat.len() % 9 != 0 || flat.iter().any(|x| !x.is_finite()) {
            return Err("Input must contain finite triangle coordinates".into());
        }
        weld_precision(&mut flat);
        if flat.is_empty() {
            return Err("Mesh has no non-degenerate triangles".into());
        }
        if inputs.len() == 1 {
            return Ok(flat);
        }
        // Arrange separate files in rows; preserve relative placement inside each file.
        let bbox = compute_bbox(&parse_triangles(&flat));
        let width = (bbox.max_x - bbox.min_x) as f64;
        let depth = (bbox.max_y - bbox.min_y) as f64;
        if x > 0.0 && x + width + margin > settings.build_width_mm {
            x = 0.0;
            y += row_depth + settings.support_spacing_mm;
            row_depth = 0.0;
        }
        for p in flat.chunks_exact_mut(3) {
            p[0] = (p[0] as f64 - bbox.min_x as f64 + x) as f32;
            p[1] = (p[1] as f64 - bbox.min_y as f64 + y) as f32;
            p[2] -= bbox.min_z;
        }
        x += width + settings.support_spacing_mm;
        row_depth = row_depth.max(depth);
        scene.extend(flat);
    }
    Ok(scene)
}

pub fn prepare(inputs: &[PathBuf], settings: &Settings, output_mesh: Option<&PathBuf>, include_support_mesh: bool) -> Result<(Vec<f32>, Estimate), DragonfruitError> {
    let started = Instant::now();
    settings.validate().map_err(DragonfruitError::InvalidSettings)?;
    let mut flat = load_inputs(inputs, settings).map_err(DragonfruitError::ModelRead)?;
    let model_triangle_count = flat.len() / 9;
    let bbox = compute_bbox(&parse_triangles(&flat));
    let margin = if settings.auto_supports {
        settings.support_base_diameter_mm
    } else {
        0.0
    };
    if (bbox.max_x - bbox.min_x) as f64 + margin > settings.build_width_mm
        || (bbox.max_y - bbox.min_y) as f64 + margin > settings.build_depth_mm
    {
        return Err(DragonfruitError::BuildPlateExceeded("Model and support bases do not fit the configured build plate".into()));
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
    let triangles = parse_triangles(&flat);
    let components = mesh_components(&triangles);
    let model_volume = mesh_volume(&flat, &components).map_err(DragonfruitError::InvalidGeometry)?;
    let columns = if settings.auto_supports {
        generate_supports(&triangles, &components, &settings)?
    } else {
        Vec::new()
    };
    let support_volume = support_volume(&columns, &settings).max(0.0);
    let max_z = compute_bbox(&triangles).max_z as f64;
    let ratio = max_z / settings.layer_height_mm;
    let layers = (ratio - 1e-6_f64.max(ratio.abs() * 1e-7)).ceil().max(1.0) as u32;
    if include_support_mesh || output_mesh.is_some() {
        for column in &columns {
            column.append_mesh(&mut flat, &settings);
        }
    }
    if let Some(path) = output_mesh { write_binary_stl(path, &flat).map_err(DragonfruitError::ModelWrite)?; }
    let model_ml = model_volume / 1000.0;
    let support_ml = support_volume / 1000.0;
    let total = model_ml + support_ml;
    let estimate = Estimate {
        material_g: total * settings.material_density_g_ml,
        material_ml: total,
        model_material_g: model_ml * settings.material_density_g_ml,
        model_material_ml: model_ml,
        support_material_g: support_ml * settings.material_density_g_ml,
        support_material_ml: support_ml,
        estimated_print_time: settings.print_time(layers),
        layers,
        support_count: columns.len(),
        support_strategy: "columns_v1",
        calculation_time: started.elapsed().as_secs_f64(),
        output_mesh: output_mesh.cloned(),
        model_triangle_count,
    };
    Ok((flat, estimate))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn settings() -> Settings {
        Settings {
            material_density_g_ml: 1.1,
            exposure_time_s: 3.0,
            bottom_exposure_time_s: 30.0,
            bottom_layer_count: 5,
            lift_distance_mm: 5.0,
            lift_speed_mm_min: 60.0,
            retract_speed_mm_min: 120.0,
            wait_before_exposure_s: 0.0,
            wait_after_exposure_s: 0.0,
            layer_height_mm: 0.05,
            build_width_mm: 192.0,
            build_depth_mm: 120.0,
            auto_supports: true,
            object_elevation_mm: 5.0,
            scan_pixel_size_mm: 0.1,
            support_spacing_mm: 3.0,
            support_pillar_diameter_mm: 1.0,
            support_tip_diameter_mm: 0.4,
            support_head_height_mm: 1.0,
            support_base_diameter_mm: 2.0,
            support_base_height_mm: 0.5,
            threads: 2,
        }
    }

    fn box_mesh(lower: [f32; 3], upper: [f32; 3]) -> Vec<Triangle> {
        let [x, y, z] = lower;
        let [a, b, c] = upper;
        let vertices = [
            [x, y, z],
            [a, y, z],
            [a, b, z],
            [x, b, z],
            [x, y, c],
            [a, y, c],
            [a, b, c],
            [x, b, c],
        ];
        let faces = [
            [0, 2, 1],
            [0, 3, 2],
            [4, 5, 6],
            [4, 6, 7],
            [0, 1, 5],
            [0, 5, 4],
            [1, 2, 6],
            [1, 6, 5],
            [2, 3, 7],
            [2, 7, 6],
            [3, 0, 4],
            [3, 4, 7],
        ];
        let flat: Vec<_> = faces
            .into_iter()
            .flatten()
            .flat_map(|vertex| vertices[vertex])
            .collect();
        parse_triangles(&flat)
    }

    #[test]
    fn reject_columns_that_cannot_fit_between_neighboring_solids() {
        let mut triangles = box_mesh([-2.0, -1.0, 5.0], [-0.1, 3.0, 11.0]);
        triangles.extend(box_mesh([0.7, -1.0, 5.0], [2.7, 3.0, 11.0]));
        triangles.extend(box_mesh([0.0, 0.0, 10.0], [0.6, 2.0, 11.0]));
        let components = mesh_components(&triangles);
        let result = generate_supports(&triangles, &components, &settings());
        assert!(result.is_err(), "A 1 mm pillar cannot fit in a 0.8 mm gap");
    }

    #[test]
    fn scans_missed_components_at_a_finer_local_resolution() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [2.0, 2.0, 7.0]);
        triangles.extend(box_mesh([6.0, 0.0, 5.0], [6.1, 0.1, 5.2]));
        let components = mesh_components(&triangles);
        let mut settings = settings();
        settings.scan_pixel_size_mm = 0.3;
        let index = XYIndex::new(&triangles, &components, 2.0);
        let coarse = project_contacts(&triangles, &components, &settings, &index, 0.3, None).unwrap();
        assert_eq!(coarse.missed_components.len(), 1);
        let columns = generate_supports(&triangles, &components, &settings).unwrap();
        let supported: HashSet<_> = columns.iter().map(|column| column.component).collect();
        assert_eq!(supported.len(), 2);
    }

    #[test]
    fn scans_small_component_when_global_fine_scan_exceeds_limit() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [40.0, 30.0, 105.0]);
        triangles.extend(box_mesh([44.0, 0.0, 5.0], [44.1, 0.1, 5.2]));
        let components = mesh_components(&triangles);
        let mut settings = settings();
        settings.scan_pixel_size_mm = 0.3;
        let index = XYIndex::new(&triangles, &components, 2.0);
        assert!(matches!(
            project_contacts(&triangles, &components, &settings, &index, 0.01, None),
            Err(DragonfruitError::ScanTooLarge(_))
        ));
        let coarse = project_contacts(&triangles, &components, &settings, &index, 0.3, None).unwrap();
        assert_eq!(coarse.missed_components.len(), 1);
        let columns = generate_supports(&triangles, &components, &settings).unwrap();
        let supported: HashSet<_> = columns.iter().map(|column| column.component).collect();
        assert_eq!(supported.len(), 2);
    }

    #[test]
    fn scans_long_thin_component_without_global_fine_grid() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [70.71068, 0.0002, 7.0]);
        for triangle in &mut triangles {
            for vertex in [&mut triangle.a, &mut triangle.b, &mut triangle.c] {
                let x = vertex.x;
                let y = vertex.y;
                vertex.x = (x - y) * std::f32::consts::FRAC_1_SQRT_2;
                vertex.y = (x + y) * std::f32::consts::FRAC_1_SQRT_2;
            }
        }
        let components = mesh_components(&triangles);
        let mut settings = settings();
        settings.scan_pixel_size_mm = 0.3;
        let columns = generate_supports(&triangles, &components, &settings).unwrap();
        assert!(!columns.is_empty());
        assert!(
            (20..=30).contains(&columns.len()),
            "generated {} columns",
            columns.len()
        );
    }

    #[test]
    fn scans_tall_model_without_allocating_a_three_dimensional_grid() {
        let triangles = box_mesh([0.0, 0.0, 5.0], [140.0, 100.0, 75.0]);
        let components = mesh_components(&triangles);
        let mut settings = settings();
        settings.scan_pixel_size_mm = 0.3;
        let index = XYIndex::new(&triangles, &components, 3.0);
        let projection = project_contacts(&triangles, &components, &settings, &index, 0.3, None).unwrap();
        assert!(projection.missed_components.is_empty());
        assert!(!projection.contacts_by_layer.is_empty());
    }

    #[test]
    fn detects_subpixel_connections_without_crossing_empty_space() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [1.0, 1.0, 6.0]);
        triangles.extend(box_mesh([0.0, 0.0, 0.0], [0.16, 1.0, 5.04]));
        let components = vec![0; triangles.len()];
        let index = XYIndex::new(&triangles, &components, 2.0);
        let projection = SupportProjection {
            width: 1,
            height: 1,
            contacts_by_layer: BTreeMap::new(),
            solids: Vec::new(),
            missed_components: HashSet::new(),
            anchored: false,
        };
        let contact = Column {
            x: 0.3,
            y: 0.31,
            base_x: 0.3,
            base_y: 0.31,
            tip_x: 0.3,
            tip_y: 0.31,
            bottom: 0.0,
            top: 5.0,
            component: 0,
        };
        let contacts = HashMap::from([((0, 0), contact)]);
        let island = SupportIsland { pixels: vec![(0, 0)], new_island: true };
        assert!(projection.continues_between_samples(&island, &contacts, 0.05, 0.3, &index));
        assert!(!index.segment_crosses_surface([0.3, 0.31], [0.1, 0.31], 5.025, 0));

        let mut separated = box_mesh([0.0, 0.0, 5.0], [0.16, 1.0, 6.0]);
        separated.extend(box_mesh([0.161, 0.0, 5.0], [1.0, 1.0, 6.0]));
        separated.extend(box_mesh([0.0, 0.0, 0.0], [0.16, 1.0, 5.04]));
        let separate_components = vec![0; separated.len()];
        let separate_index = XYIndex::new(&separated, &separate_components, 2.0);
        assert!(separate_index.segment_crosses_surface([0.3, 0.31], [0.1, 0.31], 5.025, 0));
        assert!(!projection.continues_between_samples(&island, &contacts, 0.05, 0.3, &separate_index));
    }

    #[test]
    fn diagonal_contacts_remain_separate_when_the_space_between_is_empty() {
        let mut triangles = box_mesh([0.1, 0.1, 5.0], [0.2, 0.2, 6.0]);
        triangles.extend(box_mesh([0.4, 0.4, 5.0], [0.5, 0.5, 6.0]));
        let components = vec![0; triangles.len()];
        let settings = settings();
        let index = XYIndex::new(&triangles, &components, 2.0);
        let projection = project_contacts(&triangles, &components, &settings, &index, 0.3, Some([0.15, 0.15])).unwrap();
        let contacts = projection.contacts_by_layer.values().next().unwrap();
        let islands = support_candidates(&projection, contacts, &HashMap::new(), 0.05, 10, 0, &index);
        assert_eq!(islands.len(), 2);
    }

    #[test]
    fn inclined_head_routes_a_floating_island_without_model_collisions() {
        let mut triangles = box_mesh([-1.0, 0.0, 5.0], [-0.1, 2.0, 9.0]);
        triangles.extend(box_mesh([0.7, 0.0, 5.0], [1.7, 2.0, 9.0]));
        triangles.extend(box_mesh([0.0, 0.0, 10.0], [0.6, 2.0, 11.0]));
        let components = mesh_components(&triangles);
        let index = XYIndex::new(&triangles, &components, 2.0);
        let settings = settings();
        let columns = generate_supports(&triangles, &components, &settings).unwrap();
        assert!(columns
            .iter()
            .any(|column| column.x != column.tip_x || column.y != column.tip_y));
        assert!(columns
            .iter()
            .all(|column| !index.obstructs(column, &settings)));
        for column in columns.iter().filter(|column| column.bottom > 0.0) {
            let hits = index.intersections(column.base_x, column.base_y).unwrap();
            assert!(hits
                .chunks_exact(2)
                .any(|solid| (solid[1].0 - column.bottom).abs() < 1e-5));
        }
    }

    #[test]
    fn searches_between_samples_when_a_contact_is_blocked() {
        let mut triangles = box_mesh([-1.0, 0.0, 5.0], [-0.1, 2.0, 9.0]);
        triangles.extend(box_mesh([1.4, 0.0, 5.0], [2.4, 2.0, 9.0]));
        triangles.extend(box_mesh([0.0, 0.0, 10.0], [0.6, 2.0, 11.0]));
        let components = mesh_components(&triangles);
        let index = XYIndex::new(&triangles, &components, 2.0);
        let mut settings = settings();
        settings.support_head_height_mm = 0.05;
        let contact = Column {
            x: 0.3, y: 0.97, base_x: 0.3, base_y: 0.97,
            tip_x: 0.3, tip_y: 0.97, bottom: 0.0, top: 10.0,
            component: components[24],
        };
        assert!(index.obstructs(&contact, &settings));
        assert!(index.route_column(contact, &settings).is_none());
        let routed = index.route_nearby(contact, &settings, 0.3).unwrap();
        assert!(!index.obstructs(&routed, &settings));
        assert!(routed.tip_x > contact.tip_x);
    }

    #[test]
    fn connected_arch_does_not_require_columns_inside_its_cavity() {
        let outline = [
            [-1.0, 5.0],
            [-0.1, 5.0],
            [-0.1, 10.0],
            [0.7, 10.0],
            [0.7, 5.0],
            [1.7, 5.0],
            [1.7, 11.0],
            [-1.0, 11.0],
        ];
        let vertices: Vec<_> = [0.0, 2.0]
            .into_iter()
            .flat_map(|y| outline.map(|[x, z]| [x, y, z]))
            .collect();
        let mut faces = Vec::new();
        for [a, b, c] in [
            [0, 1, 2],
            [0, 2, 7],
            [2, 3, 7],
            [3, 6, 7],
            [3, 4, 5],
            [3, 5, 6],
        ] {
            faces.extend([[a, b, c], [a + 8, c + 8, b + 8]]);
        }
        for a in 0..8 {
            let b = (a + 1) % 8;
            faces.extend([[a, b + 8, b], [a, a + 8, b + 8]]);
        }
        let flat: Vec<_> = faces
            .into_iter()
            .flatten()
            .flat_map(|vertex| vertices[vertex])
            .collect();
        let triangles = parse_triangles(&flat);
        let components = mesh_components(&triangles);
        assert!(mesh_volume(&flat, &components).unwrap() > 0.0);
        let columns = generate_supports(&triangles, &components, &settings()).unwrap();
        assert!(columns.iter().any(|column| column.x < -0.1));
        assert!(columns.iter().any(|column| column.x > 0.7));
        assert!(columns
            .iter()
            .all(|column| column.bottom == 0.0 && column.top == 5.0));
    }

    #[test]
    fn already_connected_roof_does_not_require_a_column_in_a_narrow_window() {
        let xs = [-1.0, -0.1, 0.1, 1.7];
        let zs = [5.0, 9.0, 10.0, 11.0];
        let occupied = |x: usize, z: usize| x != 1 || z != 1;
        let mut triangles = Vec::new();
        for x in 0..3 {
            for z in 0..3 {
                if !occupied(x, z) {
                    continue;
                }
                let cell = box_mesh([xs[x], 0.0, zs[z]], [xs[x + 1], 2.0, zs[z + 1]]);
                let exposed = [
                    z == 0 || !occupied(x, z - 1),
                    z == 2 || !occupied(x, z + 1),
                    true,
                    x == 2 || !occupied(x + 1, z),
                    true,
                    x == 0 || !occupied(x - 1, z),
                ];
                for (face, pair) in cell.chunks_exact(2).enumerate() {
                    if exposed[face] {
                        triangles.extend_from_slice(pair);
                    }
                }
            }
        }
        let components = mesh_components(&triangles);
        let columns = generate_supports(&triangles, &components, &settings()).unwrap();
        assert!(!columns.is_empty());
        assert!(columns
            .iter()
            .all(|column| column.bottom == 0.0 && column.top == 5.0));
    }

    #[test]
    fn every_disconnected_island_receives_a_support() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [1.0, 1.0, 7.0]);
        triangles.extend(box_mesh([1.5, 0.0, 5.0], [2.5, 1.0, 7.0]));
        let components = mesh_components(&triangles);
        let columns = generate_supports(&triangles, &components, &settings()).unwrap();
        let supported: HashSet<_> = columns.iter().map(|column| column.component).collect();
        assert_eq!(supported.len(), 2);
        assert!(columns
            .iter()
            .all(|column| column.bottom == 0.0 && column.top == 5.0));
    }

    #[test]
    fn blocked_fallback_searches_the_rest_of_the_island() {
        let mut triangles = box_mesh([-1.0, 0.0, 5.0], [-0.1, 2.0, 9.0]);
        triangles.extend(box_mesh([1.4, 0.0, 5.0], [2.4, 2.0, 9.0]));
        triangles.extend(box_mesh([0.0, 0.0, 10.0], [0.6, 2.0, 11.0]));
        let components = mesh_components(&triangles);
        let columns = generate_supports(&triangles, &components, &settings()).unwrap();
        let upper: Vec<_> = columns.iter().filter(|column| column.top == 10.0).collect();
        assert!(!upper.is_empty());
        assert!(upper.iter().all(|column| column.x > 0.39));
    }

    #[test]
    fn collision_check_includes_the_base_radius() {
        let triangles = box_mesh([0.7, -0.2, 0.0], [1.1, 0.2, 0.5]);
        let components = mesh_components(&triangles);
        let index = XYIndex::new(&triangles, &components, 2.0);
        let column = Column {
            x: 0.0,
            y: 0.0,
            base_x: 0.0,
            base_y: 0.0,
            tip_x: 0.0,
            tip_y: 0.0,
            bottom: 0.0,
            top: 5.0,
            component: 0,
        };
        assert!(index.obstructs(&column, &settings()));
        assert!(!index.obstructs(
            &Column {
                x: -2.0,
                base_x: -2.0,
                tip_x: -2.0,
                ..column
            },
            &settings()
        ));
    }

    #[test]
    fn inclined_column_exports_a_closed_mesh_with_the_estimated_volume() {
        let column = Column {
            x: 0.0,
            y: 0.0,
            base_x: 0.0,
            base_y: 0.0,
            tip_x: 0.7,
            tip_y: 0.2,
            bottom: 0.0,
            top: 5.0,
            component: 0,
        };
        let mut flat = Vec::new();
        column.append_mesh(&mut flat, &settings());
        let triangles = parse_triangles(&flat);
        let volume = mesh_volume(&flat, &mesh_components(&triangles)).unwrap();
        let polygon_factor = (std::f64::consts::TAU / 32.0).sin() / (std::f64::consts::TAU / 32.0);
        assert!((volume - column.volume(&settings()) * polygon_factor).abs() < 1e-5);
    }

    #[test]
    fn overlapping_inclined_heads_count_the_union_volume() {
        let settings = Settings {
            support_base_diameter_mm: 1.0,
            ..settings()
        };
        let columns = [
            Column {
                x: -0.8,
                y: 0.0,
                base_x: -0.8,
                base_y: 0.0,
                tip_x: -0.1,
                tip_y: 0.0,
                bottom: 0.0,
                top: 5.0,
                component: 0,
            },
            Column {
                x: 0.8,
                y: 0.0,
                base_x: 0.8,
                base_y: 0.0,
                tip_x: 0.1,
                tip_y: 0.0,
                bottom: 0.0,
                top: 5.0,
                component: 1,
            },
        ];
        let dz = 5.0 / 20_000.0;
        let expected: f64 = (0..20_000)
            .map(|layer| {
                let z = (layer as f64 + 0.5) * dz;
                let t = (z - 4.0).clamp(0.0, 1.0);
                let radius = 0.5 - 0.3 * t;
                let distance = 1.6 - 1.4 * t;
                let overlap = if distance >= 2.0 * radius {
                    0.0
                } else {
                    2.0 * radius * radius * (distance / (2.0 * radius)).acos()
                        - distance * (4.0 * radius * radius - distance * distance).sqrt() / 2.0
                };
                (2.0 * std::f64::consts::PI * radius * radius - overlap) * dz
            })
            .sum();
        let measured = support_volume(&columns, &settings);
        assert!((measured - expected).abs() < 1e-4);
        assert!(
            measured
                < columns
                    .iter()
                    .map(|column| column.volume(&settings))
                    .sum::<f64>()
                    - 1e-3
        );
    }
    #[test]
    fn cylinder_volume() {
        assert!((frustum_volume(0.0, 10.0, 2.0, 2.0) - 10.0 * std::f64::consts::PI).abs() < 1e-10);
    }

    #[test]
    fn circle_union_handles_multiple_overlaps_and_containment() {
        let pi = std::f64::consts::PI;
        let cases = [
            (vec![(0.0, 1.0), (3.0, 1.0)], 2.0 * pi),
            (vec![(0.0, 1.0), (0.0, 1.0)], pi),
            (vec![(0.0, 1.0), (0.25, 0.5)], pi),
            (
                vec![(0.0, 1.0), (1.0, 1.0)],
                2.0 * pi - 2.0 * 0.5_f64.acos() + 3.0_f64.sqrt() / 2.0,
            ),
            (
                vec![(-0.5, 1.0), (0.0, 1.0), (0.5, 1.0)],
                pi + 4.0 * (0.25_f64.asin() + 0.25 * 0.9375_f64.sqrt()),
            ),
        ];
        for (circles, expected) in cases {
            for offset in [0.0, 1000.0] {
                let circles: Vec<_> = circles
                    .iter()
                    .map(|&(x, radius)| Circle {
                        x: x + offset,
                        y: offset,
                        radius,
                    })
                    .collect();
                let area: f64 = circles
                    .iter()
                    .enumerate()
                    .map(|(id, circle)| {
                        circle.exposed_area(
                            id,
                            circles
                                .iter()
                                .copied()
                                .enumerate()
                                .filter(|(other, _)| *other != id),
                        )
                    })
                    .sum();
                assert!(
                    (area - expected).abs() < 1e-9,
                    "area={area}, expected={expected}"
                );
            }
        }
    }
    #[test]
    fn open_mesh_rejected() {
        assert!(mesh_volume(&[0., 0., 0., 1., 0., 0., 0., 1., 0.], &[0])
            .unwrap_err()
            .contains("closed"));
    }
    #[test]
    fn zero_is_canonicalized() {
        assert_eq!(vertex_key(&[0., 0., 0.]), vertex_key(&[-0., 0., 0.]));
    }
}
