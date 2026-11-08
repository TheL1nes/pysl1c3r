#[path = "core/io.rs"]
mod core_io;
#[path = "sla/supports.rs"]
mod supports;

use dragonfruit_slicing_engine::{engine::slice_with_progress_v3_to_path, SliceJobV3};
use pyo3::{exceptions::PyValueError, prelude::*};
use std::path::PathBuf;

#[pyfunction]
#[pyo3(signature = (files, settings_json, output_mesh=None))]
fn estimate(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, output_mesh: Option<PathBuf>) -> PyResult<String> {
    py.detach(move || {
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| e.to_string())?;
        if files.is_empty() { return Err("At least one model is required".to_string()); }
        let (_, result) = supports::prepare(&files, &settings, output_mesh.as_ref(), false)?;
        serde_json::to_string(&result).map_err(|e| e.to_string())
    }).map_err(PyValueError::new_err)
}

#[pyfunction]
fn slice(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, job_json: String, output: PathBuf) -> PyResult<String> {
    py.detach(move || {
        if files.is_empty() { return Err("At least one model is required".to_string()); }
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| e.to_string())?;
        let pool = rayon::ThreadPoolBuilder::new().num_threads(settings.threads as usize).build().map_err(|e| e.to_string())?;
        pool.install(|| {
            let (flat, estimate) = supports::prepare(&files, &settings, None, true)?;
            let mut job: SliceJobV3 = serde_json::from_str(&job_json).map_err(|e| e.to_string())?;
            job.triangles_xyz = flat;
            job.total_layers = estimate.layers;
            job.model_triangle_count = estimate.model_triangle_count as u32;
            slice_with_progress_v3_to_path(&job, &output, None, None).map_err(|e| e.to_string())?;
            serde_json::to_string(&estimate).map_err(|e| e.to_string())
        })
    }).map_err(PyValueError::new_err)
}

#[derive(serde::Serialize)]
struct ModelInfo {
    min_x: f32,
    min_y: f32,
    min_z: f32,
    max_x: f32,
    max_y: f32,
    max_z: f32,
    number_of_facets: usize,
    volume: f64,
    number_of_parts: usize,
    manifold: bool,
}

#[pyfunction]
fn info(py: Python<'_>, file: PathBuf) -> PyResult<String> {
    py.detach(move || {
        let flat = if file.extension().and_then(|s| s.to_str()) == Some("bin") { core_io::read_positions_bin(&file)? } else { core_io::load_binary_stl(&file)? };
        if flat.is_empty() || flat.len() % 9 != 0 || flat.iter().any(|v| !v.is_finite()) { return Err("Invalid triangle coordinates".to_string()); }
        let triangles = dragonfruit_slicing_engine::geometry::parse_triangles(&flat);
        let bbox = core_io::compute_bbox(&triangles);
        let components = supports::mesh_components(&triangles);
        let volume = supports::mesh_volume(&flat, &components)?;
        serde_json::to_string(&ModelInfo {
            min_x: bbox.min_x, min_y: bbox.min_y, min_z: bbox.min_z,
            max_x: bbox.max_x, max_y: bbox.max_y, max_z: bbox.max_z,
            number_of_facets: flat.len() / 9,
            volume,
            number_of_parts: components.iter().max().map(|n| n + 1).unwrap_or(0),
            manifold: true,
        }).map_err(|e| e.to_string())
    }).map_err(PyValueError::new_err)
}

#[pyfunction]
fn export_project(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, output: PathBuf) -> PyResult<()> {
    py.detach(move || {
        if files.is_empty() { return Err("At least one model is required".to_string()); }
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| e.to_string())?;
        let flat = supports::load_inputs(&files, &settings)?;
        core_io::write_3mf(&output, &flat)
    }).map_err(PyValueError::new_err)
}

#[pyfunction]
fn preview_layers(py: Python<'_>, file: PathBuf, layers: Vec<u32>) -> PyResult<Vec<Vec<u8>>> {
    py.detach(move || layers.into_iter().map(|layer|
        dragonfruit_slicing_engine::engine::read_layer_preview_png_by_format_hint(&file, layer, "").map_err(|e| e.to_string())
    ).collect::<Result<Vec<_>, _>>()).map_err(PyValueError::new_err)
}

#[pymodule]
fn bindings(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(estimate, m)?)?;
    m.add_function(wrap_pyfunction!(slice, m)?)?;
    m.add_function(wrap_pyfunction!(info, m)?)?;
    m.add_function(wrap_pyfunction!(export_project, m)?)?;
    m.add_function(wrap_pyfunction!(preview_layers, m)?)?;
    m.add("__all__", vec!["estimate", "export_project", "info", "preview_layers", "slice"])?;
    Ok(())
}
