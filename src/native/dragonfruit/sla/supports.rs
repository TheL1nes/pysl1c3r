// SPDX-License-Identifier: AGPL-3.0-or-later
use crate::core_io::{compute_bbox, load_binary_stl, read_positions_bin, write_binary_stl, BBox};
use crate::layers::{self, TriangleSweep};
use dragonfruit_slicing_engine::geometry::{parse_triangles, Triangle};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::path::PathBuf;
use std::time::Instant;

const WELD_SCALE: f64 = layers::COORDINATE_SCALE;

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
    max_print_height_mm: Option<f64>,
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
    pub fn validate(&self) -> Result<(), String> {
        if self.max_print_height_mm
            .is_some_and(|height| !height.is_finite() || height <= 0.0)
        {
            return Err("max_print_height_mm must be finite and positive".into());
        }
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
    // Use the same coordinate precision as the polygon cross-sections.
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

fn component_root(parents: &mut [usize], mut id: usize) -> usize {
    while parents[id] != id {
        parents[id] = parents[parents[id]];
        id = parents[id];
    }
    id
}

pub fn mesh_components(triangles: &[Triangle]) -> Vec<usize> {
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
                let a = component_root(&mut parents, id);
                let b = component_root(&mut parents, neighbor);
                parents[a.max(b)] = a.min(b);
            } else {
                edges.insert(edge, id);
            }
        }
    }
    (0..triangles.len())
        .map(|id| component_root(&mut parents, id))
        .collect()
}

pub fn vertices_manifold(flat: &[f32]) -> bool {
    let mut parents: Vec<_> = (0..flat.len() / 3).collect();
    let mut edges = HashMap::new();
    let mut vertices = HashMap::new();
    for (id, triangle) in flat.chunks_exact(9).enumerate() {
        let v = [vertex_key(&triangle[0..3]), vertex_key(&triangle[3..6]), vertex_key(&triangle[6..9])];
        if v[0] == v[1] || v[1] == v[2] || v[2] == v[0] { continue; }
        for corner in 0..3 { vertices.entry(v[corner]).or_insert(id * 3 + corner); }
        for (a, b) in [(0, 1), (1, 2), (2, 0)] {
            let (key, corners) = if v[a] < v[b] {
                ((v[a], v[b]), (id * 3 + a, id * 3 + b))
            } else {
                ((v[b], v[a]), (id * 3 + b, id * 3 + a))
            };
            if let Some(&(other_a, other_b)) = edges.get(&key) {
                for (current, other) in [(corners.0, other_a), (corners.1, other_b)] {
                    let a = component_root(&mut parents, current);
                    let b = component_root(&mut parents, other);
                    parents[a.max(b)] = a.min(b);
                }
            } else {
                edges.insert(key, corners);
            }
        }
    }
    for (id, triangle) in flat.chunks_exact(9).enumerate() {
        let v = [vertex_key(&triangle[0..3]), vertex_key(&triangle[3..6]), vertex_key(&triangle[6..9])];
        if v[0] == v[1] || v[1] == v[2] || v[2] == v[0] { continue; }
        for corner in 0..3 {
            if component_root(&mut parents, id * 3 + corner) != component_root(&mut parents, vertices[&v[corner]]) {
                return false;
            }
        }
    }
    true
}

#[pyo3::pyclass(get_all)]
pub struct GeometryDiagnostics {
    pub open_edges: usize,
    pub non_manifold_edges: usize,
    pub non_manifold_vertices: Option<bool>,
    pub inconsistent_winding_edges: usize,
    pub degenerate_faces: usize,
    pub disconnected: Option<bool>,
    pub outward_orientation: Option<bool>,
    pub self_intersections: Option<bool>,
}

pub fn inspect_geometry(flat: &[f32]) -> GeometryDiagnostics {
    let mut edges: HashMap<(Vertex, Vertex), (usize, i64)> = HashMap::new();
    let mut valid = Vec::with_capacity(flat.len());
    let mut degenerate_faces = 0;
    for triangle in flat.chunks_exact(9) {
        let u = [0, 1, 2].map(|i| triangle[i + 3] as f64 - triangle[i] as f64);
        let v = [0, 1, 2].map(|i| triangle[i + 6] as f64 - triangle[i] as f64);
        let cross = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
        if cross.iter().all(|value| *value == 0.0) {
            degenerate_faces += 1;
            continue;
        }
        valid.extend_from_slice(triangle);
        let a = vertex_key(&triangle[0..3]);
        let b = vertex_key(&triangle[3..6]);
        let c = vertex_key(&triangle[6..9]);
        for (u, v) in [(a, b), (b, c), (c, a)] {
            let (key, direction) = if u < v { ((u, v), 1) } else { ((v, u), -1) };
            let edge = edges.entry(key).or_default();
            edge.0 += 1;
            edge.1 += direction;
        }
    }
    let components = mesh_components(&parse_triangles(&valid));
    let non_manifold_edges = edges.values().filter(|(count, _)| *count > 2).count();
    GeometryDiagnostics {
        open_edges: edges.values().filter(|(count, _)| *count == 1).count(),
        non_manifold_edges,
        non_manifold_vertices: (non_manifold_edges == 0).then(|| !vertices_manifold(&valid)),
        inconsistent_winding_edges: edges.values().filter(|(count, winding)| *count == 2 && *winding != 0).count(),
        degenerate_faces,
        disconnected: (non_manifold_edges == 0)
            .then(|| components.into_iter().collect::<std::collections::HashSet<_>>().len() > 1),
        outward_orientation: None,
        self_intersections: None,
    }
}

struct XYIndex<'a> {
    triangles: &'a [Triangle],
    cells: HashMap<(i32, i32), Vec<usize>>,
    cell_mm: f64,
    components: &'a [usize],
    min_z: f64,
    orientation: i32,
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
            min_z: triangles
                .iter()
                .map(|t| t.z_min as f64)
                .fold(f64::INFINITY, f64::min),
            orientation: if triangles
                .iter()
                .map(|t| {
                    let a = [t.a.x as f64, t.a.y as f64, t.a.z as f64];
                    let b = [t.b.x as f64, t.b.y as f64, t.b.z as f64];
                    let c = [t.c.x as f64, t.c.y as f64, t.c.z as f64];
                    a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                        + a[2] * (b[0] * c[1] - b[1] * c[0])
                })
                .sum::<f64>()
                > 0.0
            {
                1
            } else {
                -1
            },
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
            while end < hits.len() && (hits[end].0 - hits[start].0).abs() < 1e-9 {
                end += 1;
            }
            let next_winding = winding + hits[start..end].iter().map(|hit| hit.1).sum::<i32>();
            // Consistent winding preserves cavities and merges overlapping solids.
            if (winding * self.orientation < 0) != (next_winding * self.orientation < 0) {
                crossings.push((hits[start].0, hits[start].2));
            }
            winding = next_winding;
            start = end;
        }
        (winding == 0).then_some(crossings)
    }

    fn contact_at(&self, x: f64, y: f64, z: f64, step: f64) -> Option<Column> {
        let jitter = 1.0 / WELD_SCALE;
        let (x, y, hits) = [(0.0, 0.0), (jitter, jitter / 2.0), (-jitter, jitter / 2.0)]
            .into_iter()
            .find_map(|(dx, dy)| {
                self.intersections(x + dx, y + dy)
                    .map(|hits| (x + dx, y + dy, hits))
            })?;
        let mut bottom = 0.0;
        for solid in hits.chunks_exact(2) {
            let (top, component) = solid[0];
            if top <= z && z < solid[1].0 && top - bottom > 1e-5 {
                return Some(Column {
                    x,
                    y,
                    base_x: x,
                    base_y: y,
                    tip_x: x,
                    tip_y: y,
                    bottom,
                    top,
                    component,
                    inclined: false,
                });
            }
            // A lower shell thinner than a layer may never be printed. It
            // cannot anchor a support unless an earlier slice intersects it.
            let first_plane = ((solid[0].0 / step - 0.5).ceil() + 0.5) * step;
            if first_plane < solid[1].0 && first_plane < z {
                bottom = solid[1].0;
            }
        }
        None
    }

    fn obstructs(&self, column: &Column, settings: &Settings) -> bool {
        // Allow contact penetration by one tip radius at each model-facing end.
        let contact = settings.support_tip_diameter_mm / 2.0;
        let bottom = column.bottom + if column.bottom > 1e-5 { contact } else { 0.0 };
        let top = column.top - contact;
        if top <= self.min_z || bottom >= top {
            return false;
        }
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
        // Surface clipping alone misses a column fully enclosed by the model.
        let z = (bottom + top) / 2.0;
        let (x, y) = column.center(z, settings);
        let jitter = 1.0 / WELD_SCALE;
        [(0.0, 0.0), (jitter, jitter / 2.0), (-jitter, jitter / 2.0)]
            .into_iter()
            .find_map(|(dx, dy)| self.intersections(x + dx, y + dy))
            .is_some_and(|hits| {
                hits.chunks_exact(2)
                    .any(|solid| solid[0].0 < z && z < solid[1].0)
            })
    }

    fn route_column(&self, contact: Column, settings: &Settings) -> Option<Column> {
        let slope_limit = settings.support_tip_diameter_mm / (2.0 * settings.layer_height_mm);
        let local_head = settings
            .support_head_height_mm
            .min((contact.top - contact.bottom) / 3.0);
        let distances = (1..=4)
            .map(|i| local_head * i as f64 / 4.0)
            .chain(
                (1..=4)
                    .filter(move |_| local_head < settings.support_head_height_mm)
                    .map(|i| settings.support_head_height_mm * i as f64 / 4.0),
            )
            .chain(
                (1..=4)
                    .filter(move |_| slope_limit > 1.0)
                    .map(|i| settings.support_head_height_mm * slope_limit * i as f64 / 4.0),
            );
        for distance in distances {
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
                    if distance > head * slope_limit + 1e-6 || contact.top - head > upper + 1e-6 {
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
                if distance <= base.min(head) * slope_limit + 1e-6 {
                    let column = Column { x, y, ..contact };
                    if !self.obstructs(&column, settings) {
                        return Some(column);
                    }
                }
            }
        }
        None
    }

    fn route_growing_island(
        &self,
        island: &layers::Shape,
        z: f64,
        settings: &Settings,
    ) -> Option<Column> {
        let step = settings.layer_height_mm;
        let contact_depth = settings.support_tip_diameter_mm / 2.0;
        let root_layer = (z / step - 0.5).round() as f32;
        let previous_z = ((root_layer - 0.5) * step as f32) as f64;
        for layer in 1..=(contact_depth / step).floor() as u32 {
            let next_z = ((root_layer + layer as f32 + 0.5) * step as f32) as f64;
            let triangles: Vec<_> = self
                .triangles
                .iter()
                .filter(|t| t.z_min as f64 <= next_z && next_z < t.z_max as f64)
                .collect();
            let future = layers::slice(&triangles, next_z, self.orientation);
            let regions = layers::contact_region(island, &future, settings.support_head_height_mm);
            let contacts = || {
                regions
                    .iter()
                    .flat_map(|shape| {
                        layers::contacts(shape, settings.support_tip_diameter_mm / 4.0, 8)
                    })
                    .filter_map(|[x, y]| self.contact_at(x, y, next_z, step))
                    .filter(|column| column.top >= z && column.top - z <= contact_depth)
            };
            let covers_first_layer = |column: &Column| {
                let circle = column.circle(previous_z, settings);
                circle.radius > 0.0
                    && layers::intersects_support(island, circle.x, circle.y, circle.radius)
            };
            if let Some(column) = contacts()
                .find(|column| covers_first_layer(column) && !self.obstructs(column, settings))
            {
                return Some(column);
            }
            if let Some(column) = contacts()
                .filter_map(|column| self.route_column(column, settings))
                .find(covers_first_layer)
            {
                return Some(column);
            };
        }
        None
    }

    fn route_inclined(&self, contact: Column, settings: &Settings) -> Option<Column> {
        // Adjacent printed sections retain overlap even at the narrowest tip.
        let slope_limit = settings.support_tip_diameter_mm / (2.0 * settings.layer_height_mm);
        let mut distance = settings.support_head_height_mm;
        while distance <= contact.top * slope_limit {
            for direction in 0..32 {
                let angle = direction as f64 * std::f64::consts::TAU / 32.0;
                let x = contact.tip_x + distance * angle.cos();
                let y = contact.tip_y + distance * angle.sin();
                let radius = settings.support_base_diameter_mm / 2.0;
                if x.abs() + radius > settings.build_width_mm / 2.0
                    || y.abs() + radius > settings.build_depth_mm / 2.0
                {
                    continue;
                }
                let Some(hits) = self.intersections(x, y) else {
                    continue;
                };
                let bottoms = std::iter::once(0.0).chain(hits.chunks_exact(2).map(|solid| solid[1].0));
                for bottom in bottoms {
                    if (contact.top - bottom) * slope_limit < distance {
                        continue;
                    }
                    let column = Column {
                        x: (x + contact.tip_x) / 2.0,
                        y: (y + contact.tip_y) / 2.0,
                        base_x: x,
                        base_y: y,
                        bottom,
                        inclined: true,
                        ..contact
                    };
                    if !self.obstructs(&column, settings) {
                        return Some(column);
                    }
                }
            }
            distance *= 2.0;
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
    inclined: bool,
}

fn frustum_volume(z0: f64, z1: f64, d0: f64, d1: f64) -> f64 {
    std::f64::consts::PI * (z1 - z0) * (d0 * d0 + d0 * d1 + d1 * d1) / 12.0
}

impl Column {
    fn center(&self, z: f64, settings: &Settings) -> (f64, f64) {
        if self.inclined {
            let t = ((z - self.bottom) / (self.top - self.bottom)).clamp(0.0, 1.0);
            return (
                self.base_x + t * (self.tip_x - self.base_x),
                self.base_y + t * (self.tip_y - self.base_y),
            );
        }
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
                if section == 0 && i > 0 && i < sides - 1 {
                    for p in [point(0.0, z0, d0), p1, p0] {
                        flat.extend(p);
                    }
                }
                if section == 2 && i > 0 && i < sides - 1 {
                    for p in [point(0.0, z1, d1), p3, p2] {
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

#[derive(Debug)]
pub enum DragonfruitError {
    ProjectionWorker(String),
    Collision(String),
    NoContacts(String),
    BuildPlateExceeded(String),
    InvalidSettings(String),
    UnsupportedCtbTiming(String),
    ModelRead(String),
    InvalidGeometry(String),
    ModelWrite(String),
    ArchiveWrite(String),
    Serialization(String),
}

fn generate_supports(
    triangles: &[Triangle],
    components: &[usize],
    settings: &Settings,
) -> Result<Vec<Column>, DragonfruitError> {
    let bbox = compute_bbox(triangles);
    if triangles.iter().flat_map(|t| [&t.a, &t.b, &t.c]).any(|p| {
        [p.x, p.y, p.z]
            .into_iter()
            .any(|v| !v.is_finite() || (v as f64).abs() * WELD_SCALE >= (1_i64 << 61) as f64)
    }) {
        return Err(DragonfruitError::InvalidGeometry(
            "Coordinates exceed the precision range of the support geometry".into(),
        ));
    }
    let extent = (bbox.max_x - bbox.min_x).max(bbox.max_y - bbox.min_y) as f64;
    let area = (bbox.max_x - bbox.min_x) as f64 * (bbox.max_y - bbox.min_y) as f64;
    // Target about 64 triangles per cell; cap the grid at 64 cells per axis.
    let cell_mm = (extent / 64.0)
        .max((area / triangles.len() as f64).sqrt() * 8.0)
        .max(1.0 / WELD_SCALE);
    let index = XYIndex::new(triangles, components, cell_mm);
    let mut sweep = TriangleSweep::new(triangles);
    let mut previous = Vec::new();
    let mut columns: Vec<Column> = Vec::new();
    let mut covered: HashMap<(i32, i32), Vec<usize>> = HashMap::new();
    let step = settings.layer_height_mm;
    let spacing = settings.support_spacing_mm;
    if bbox.max_z as f64 / step > u32::MAX as f64 {
        return Err(DragonfruitError::InvalidSettings(
            "Layer count exceeds the supported 32-bit range".into(),
        ));
    }
    let first = (bbox.min_z as f64 / step - 0.5).ceil().max(0.0) as u32;
    let last = (bbox.max_z as f64 / step - 0.5).ceil().max(0.0) as u32;
    for layer in first..last {
        // Match the native rasterizer's f32 layer plane.
        let z = ((layer as f32 + 0.5) * step as f32) as f64;
        let previous_z = ((layer as f32 - 0.5) * step as f32) as f64;
        let current = layers::slice(&sweep.at(z), z, index.orientation);
        for shape in &current {
            let mut supported = !layers::intersection(shape, &previous).is_empty()
                || columns.iter().any(|column| {
                    let circle = column.circle(previous_z, settings);
                    circle.radius > 0.0
                        && layers::intersects_support(shape, circle.x, circle.y, circle.radius)
                });
            let new_regions = layers::difference(shape, &previous);
            let contacts = new_regions
                .iter()
                .flat_map(|region| layers::contacts(region, spacing / 4.0, 1))
                .filter_map(|[x, y]| index.contact_at(x, y, z, step));
            for contact in contacts {
                let cell = (
                    (contact.x / spacing).floor() as i32,
                    (contact.y / spacing).floor() as i32,
                );
                let duplicate = (-1..=1).any(|dy| {
                    (-1..=1).any(|dx| {
                        covered
                            .get(&(cell.0 + dx, cell.1 + dy))
                            .into_iter()
                            .flatten()
                            .any(|&id| {
                                let old = columns[id];
                                old.component == contact.component
                                    && (old.bottom - contact.bottom).abs() < step * 2.0
                                    && (old.top - contact.top).abs() < spacing
                                    && (old.tip_x - contact.tip_x).hypot(old.tip_y - contact.tip_y)
                                        < spacing - 1e-6
                            })
                    })
                });
                if supported && duplicate {
                    continue;
                }
                if index.obstructs(&contact, settings) {
                    continue;
                }
                covered.entry(cell).or_default().push(columns.len());
                columns.push(contact);
                supported = true;
            }
            if !supported {
                let contacts = || {
                    layers::contacts(shape, settings.support_tip_diameter_mm / 4.0, 8)
                        .filter_map(|[x, y]| index.contact_at(x, y, z, step))
                };
                let routed = contacts()
                    .find(|contact| !index.obstructs(contact, settings))
                    .or_else(|| {
                        contacts().find_map(|contact| index.route_column(contact, settings))
                    })
                    .or_else(|| index.route_growing_island(shape, z, settings))
                    .or_else(|| {
                        contacts().find_map(|contact| index.route_inclined(contact, settings))
                    });
                if let Some(column) = routed {
                    let cell = (
                        (column.tip_x / spacing).floor() as i32,
                        (column.tip_y / spacing).floor() as i32,
                    );
                    covered.entry(cell).or_default().push(columns.len());
                    columns.push(column);
                } else {
                    return Err(DragonfruitError::Collision(format!(
                        "No collision-free support for a disconnected island at Z {z:.5} mm"
                    )));
                }
            }
        }
        previous = current;
    }
    if columns.is_empty() {
        return Err(DragonfruitError::NoContacts(
            "No printable cross-section at the configured layer height".into(),
        ));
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

fn layer_count(height: f64, layer_height: f64) -> u32 {
    let ratio = height / layer_height;
    (ratio - 1e-6_f64.max(ratio.abs() * 1e-7)).ceil().max(1.0) as u32
}

fn fits_bbox(bbox: &BBox, settings: &Settings) -> bool {
    let margin = if settings.auto_supports { settings.support_base_diameter_mm } else { 0.0 };
    let elevation = if settings.auto_supports {
        settings.object_elevation_mm
    } else {
        0.0
    };
    (bbox.max_x - bbox.min_x) as f64 + margin <= settings.build_width_mm
        && (bbox.max_y - bbox.min_y) as f64 + margin <= settings.build_depth_mm
        && settings.max_print_height_mm.is_none_or(|height| {
            let model_height = (bbox.max_z - bbox.min_z) as f64 + elevation;
            let printed_height = layer_count(model_height, settings.layer_height_mm) as f64
                * settings.layer_height_mm;
            model_height <= height + 1e-9 && printed_height <= height + 1e-9
        })
}

pub fn fits_build_volume(inputs: &[PathBuf], settings: &Settings) -> Result<bool, DragonfruitError> {
    settings.validate().map_err(DragonfruitError::InvalidSettings)?;
    let flat = load_inputs(inputs, settings).map_err(DragonfruitError::ModelRead)?;
    Ok(fits_bbox(&compute_bbox(&parse_triangles(&flat)), settings))
}

pub fn prepare(inputs: &[PathBuf], settings: &Settings, output_mesh: Option<&PathBuf>, include_support_mesh: bool) -> Result<(Vec<f32>, Estimate), DragonfruitError> {
    let started = Instant::now();
    settings.validate().map_err(DragonfruitError::InvalidSettings)?;
    let mut flat = load_inputs(inputs, settings).map_err(DragonfruitError::ModelRead)?;
    let model_triangle_count = flat.len() / 9;
    let bbox = compute_bbox(&parse_triangles(&flat));
    if !fits_bbox(&bbox, settings) {
        return Err(DragonfruitError::BuildPlateExceeded("Model and supports do not fit the configured build volume".into()));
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
    let layers = layer_count(max_z, settings.layer_height_mm);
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
    use std::collections::HashSet;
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
            max_print_height_mm: None,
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
    fn open_channel_can_be_routed_but_enclosed_channel_rejects_wide_pillars() {
        let mut triangles = box_mesh([-2.0, -1.0, 5.0], [-0.1, 3.0, 11.0]);
        triangles.extend(box_mesh([0.7, -1.0, 5.0], [2.7, 3.0, 11.0]));
        triangles.extend(box_mesh([0.0, 0.0, 10.0], [0.6, 2.0, 11.0]));
        let components = mesh_components(&triangles);
        let columns = generate_supports(&triangles, &components, &settings()).unwrap();
        let index = XYIndex::new(&triangles, &components, 2.0);
        assert!(columns
            .iter()
            .all(|column| !index.obstructs(column, &settings())));
        let upper = columns
            .iter()
            .find(|column| (column.top - 10.0).abs() < 1e-5)
            .unwrap();
        assert!(upper.inclined || upper.max_offset() > settings().support_head_height_mm);
        for column in &columns {
            for (z0, z1, _, _) in column.sections(&settings()) {
                let (a, b) = (
                    column.center(z0, &settings()),
                    column.center(z1, &settings()),
                );
                let shift_per_layer =
                    (b.0 - a.0).hypot(b.1 - a.1) / (z1 - z0) * settings().layer_height_mm;
                assert!(shift_per_layer <= settings().support_tip_diameter_mm / 2.0 + 1e-6);
            }
        }
        triangles.extend(box_mesh([-1.9, -0.9, 5.0], [2.6, -0.1, 11.0]));
        triangles.extend(box_mesh([-1.9, 2.1, 5.0], [2.6, 2.9, 11.0]));
        let components = mesh_components(&triangles);
        let result = generate_supports(&triangles, &components, &settings());
        assert!(result.is_err(), "A 1 mm pillar cannot fit in a 0.8 mm gap");
    }

    #[test]
    fn supports_subpixel_components() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [2.0, 2.0, 7.0]);
        triangles.extend(box_mesh([6.0, 0.0, 5.0], [6.1, 0.1, 5.2]));
        let components = mesh_components(&triangles);
        let mut settings = settings();
        settings.scan_pixel_size_mm = 0.3;
        let columns = generate_supports(&triangles, &components, &settings).unwrap();
        let supported: HashSet<_> = columns.iter().map(|column| column.component).collect();
        assert_eq!(supported.len(), 2);
    }

    #[test]
    fn supports_small_component_beside_large_model() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [40.0, 30.0, 105.0]);
        triangles.extend(box_mesh([44.0, 0.0, 5.0], [44.1, 0.1, 5.2]));
        let components = mesh_components(&triangles);
        let mut settings = settings();
        settings.scan_pixel_size_mm = 0.3;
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
        let columns = generate_supports(&triangles, &components, &settings).unwrap();
        assert!(!columns.is_empty());
    }

    #[test]
    fn slice_topology_preserves_subpixel_gaps_and_holes() {
        let mut triangles = box_mesh([0.0, 0.0, 5.0], [0.16, 1.0, 6.0]);
        triangles.extend(box_mesh([0.161, 0.0, 5.0], [1.0, 1.0, 6.0]));
        let refs: Vec<_> = triangles.iter().collect();
        assert_eq!(layers::slice(&refs, 5.025, 1).len(), 2);

        let mut shell = box_mesh([0.0, 0.0, 0.0], [10.0, 10.0, 10.0]);
        let mut cavity = box_mesh([2.0, 2.0, 2.0], [8.0, 8.0, 8.0]);
        for triangle in &mut cavity {
            std::mem::swap(&mut triangle.b, &mut triangle.c);
            triangle.dir_x = -triangle.dir_x;
            triangle.dir_y = -triangle.dir_y;
        }
        shell.extend(cavity);
        let refs: Vec<_> = shell.iter().collect();
        let sliced = layers::slice(&refs, 5.025, 1);
        assert_eq!(sliced.len(), 1);
        assert_eq!(sliced[0].len(), 2);
        assert!(
            layers::contacts(&sliced[0], 0.5, 1).all(|[x, y]| x < 2.0 || x > 8.0 || y < 2.0 || y > 8.0)
        );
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
            .all(|column| column.bottom.abs() < 1e-8 && (column.top - 5.0).abs() < 1e-8));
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
            .all(|column| column.bottom.abs() < 1e-8 && (column.top - 5.0).abs() < 1e-8));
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
            .all(|column| column.bottom.abs() < 1e-8 && (column.top - 5.0).abs() < 1e-8));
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
        let index = XYIndex::new(&triangles, &components, 2.0);
        assert!(upper.iter().all(|column| !index.obstructs(column, &settings())));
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
            component: 0, inclined: false,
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
    fn collision_check_rejects_a_column_inside_a_solid() {
        let triangles = box_mesh([-5.0, -5.0, -1.0], [5.0, 5.0, 10.0]);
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
            inclined: false,
        };
        assert!(index.obstructs(&column, &settings()));

        let mut hollow = triangles.clone();
        let mut cavity = box_mesh([-2.0, -2.0, -0.5], [2.0, 2.0, 8.0]);
        for triangle in &mut cavity {
            std::mem::swap(&mut triangle.b, &mut triangle.c);
            triangle.dir_x = -triangle.dir_x;
            triangle.dir_y = -triangle.dir_y;
        }
        hollow.extend(cavity);
        let components = mesh_components(&hollow);
        let index = XYIndex::new(&hollow, &components, 2.0);
        assert!(!index.obstructs(&column, &settings()));
        assert!(index.obstructs(
            &Column {
                x: 3.0,
                base_x: 3.0,
                tip_x: 3.0,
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
            component: 0, inclined: false,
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
                component: 0, inclined: false,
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
                component: 1, inclined: false,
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
    fn folded_faces_do_not_create_phantom_islands() {
        let outline = [[0.0, 0.0], [4.0, 0.0], [0.0, 4.0], [1.0, 4.0]];
        let vertices: Vec<_> = [5.0, 7.0]
            .into_iter()
            .flat_map(|z| outline.map(|[x, y]| [x, y, z]))
            .collect();
        let mut faces = vec![[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7]];
        for a in 0..4 {
            let b = (a + 1) % 4;
            faces.extend([[a, b, b + 4], [a, b + 4, a + 4]]);
        }
        let flat: Vec<_> = faces
            .into_iter()
            .flatten()
            .flat_map(|id| vertices[id])
            .collect();
        let mut triangles = parse_triangles(&flat);
        let components = mesh_components(&triangles);
        assert!((mesh_volume(&flat, &components).unwrap() - 12.0).abs() < 1e-8);
        for orientation in [1, -1] {
            let refs: Vec<_> = triangles.iter().collect();
            let shapes = layers::slice(&refs, 5.025, orientation);
            assert_eq!(shapes.len(), 1);
            assert!(shapes[0].iter().flatten().all(|p| p.y <= 320_000));
            let columns = generate_supports(&triangles, &components, &settings()).unwrap();
            assert!(!columns.is_empty());
            assert!(columns.iter().all(|column| column.tip_y <= 3.2));
            for triangle in &mut triangles {
                std::mem::swap(&mut triangle.b, &mut triangle.c);
                triangle.dir_x = -triangle.dir_x;
                triangle.dir_y = -triangle.dir_y;
            }
        }
    }

    #[test]
    fn later_contact_still_supports_the_first_layer_of_a_growing_island() {
        let vertices = [
            [0.0, 0.0, 5.0],
            [-1.0, -1.0, 6.0],
            [1.0, -1.0, 6.0],
            [1.0, 1.0, 6.0],
            [-1.0, 1.0, 6.0],
        ];
        let faces = [
            [0, 2, 1],
            [0, 3, 2],
            [0, 4, 3],
            [0, 1, 4],
            [1, 2, 3],
            [1, 3, 4],
        ];
        let flat: Vec<_> = faces
            .into_iter()
            .flatten()
            .flat_map(|id| vertices[id])
            .collect();
        let triangles = parse_triangles(&flat);
        let components = mesh_components(&triangles);
        let index = XYIndex::new(&triangles, &components, 2.0);
        let refs: Vec<_> = triangles.iter().collect();
        let island = layers::slice(&refs, 5.025, 1);
        let column = index
            .route_growing_island(&island[0], 5.025, &settings())
            .unwrap();
        assert!(column.top > 5.025);
        assert!(!index.obstructs(&column, &settings()));
        let footprint = column.circle(4.975, &settings());
        assert!(layers::intersects_support(
            &island[0],
            footprint.x,
            footprint.y,
            footprint.radius
        ));
    }

    #[test]
    fn sub_layer_gaps_and_unsampled_lower_shells_receive_supports() {
        for (lower_top, upper_bottom, expected_bottom) in [(5.01, 5.02, 0.0), (5.117, 5.16, 5.117)] {
            let mut triangles = box_mesh([0.0, 0.0, 5.0], [1.0, 1.0, lower_top]);
            triangles.extend(box_mesh([0.0, 0.0, upper_bottom], [1.0, 1.0, 6.0]));
            let components = mesh_components(&triangles);
            let columns = generate_supports(&triangles, &components, &settings()).unwrap();
            assert!(columns
                .iter()
                .any(|column| (column.top - upper_bottom as f64).abs() < 1e-5
                    && (column.bottom - expected_bottom).abs() < 1e-5));
        }
    }

    #[test]
    fn inclined_shaft_clears_an_obstacle_and_exports_a_closed_mesh() {
        let triangles = box_mesh([-0.5, -0.5, 4.0], [0.5, 0.5, 8.0]);
        let components = mesh_components(&triangles);
        let index = XYIndex::new(&triangles, &components, 2.0);
        let contact = Column {
            x: 0.0,
            y: 0.0,
            base_x: 0.0,
            base_y: 0.0,
            tip_x: 0.0,
            tip_y: 0.0,
            bottom: 0.0,
            top: 10.0,
            component: 0,
            inclined: false,
        };
        let column = index.route_inclined(contact, &settings()).unwrap();
        assert!(column.inclined);
        assert!(!index.obstructs(&column, &settings()));
        let mut flat = Vec::new();
        column.append_mesh(&mut flat, &settings());
        let mesh = parse_triangles(&flat);
        let volume = mesh_volume(&flat, &mesh_components(&mesh)).unwrap();
        let polygon_factor = (std::f64::consts::TAU / 32.0).sin() / (std::f64::consts::TAU / 32.0);
        assert!((volume - column.volume(&settings()) * polygon_factor).abs() < 1e-5);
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
