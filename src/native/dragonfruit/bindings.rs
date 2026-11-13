#[path = "core/io.rs"]
mod core_io;
#[path = "sla/supports.rs"]
mod supports;
#[path = "sla/layers.rs"]
mod layers;

use dragonfruit_slicing_engine::{engine::slice_with_progress_v3_to_path, SliceJobV3};
use pyo3::{exceptions::PyValueError, prelude::*};
use std::collections::HashSet;
use std::path::PathBuf;

pyo3::create_exception!(bindings, SupportScanTooLargeError, PyValueError);
pyo3::create_exception!(bindings, AmbiguousSupportGeometryError, PyValueError);
pyo3::create_exception!(bindings, SupportProjectionWorkerError, PyValueError);
pyo3::create_exception!(bindings, SupportScanMissedComponentError, PyValueError);
pyo3::create_exception!(bindings, SupportLimitExceededError, PyValueError);
pyo3::create_exception!(bindings, SupportCollisionError, PyValueError);
pyo3::create_exception!(bindings, NoSupportContactsError, PyValueError);
pyo3::create_exception!(bindings, BuildPlateExceededError, PyValueError);
pyo3::create_exception!(bindings, InvalidSlicerSettingsError, PyValueError);
pyo3::create_exception!(bindings, ModelReadError, PyValueError);
pyo3::create_exception!(bindings, InvalidModelGeometryError, PyValueError);
pyo3::create_exception!(bindings, ModelWriteError, PyValueError);
pyo3::create_exception!(bindings, SliceArchiveError, PyValueError);
pyo3::create_exception!(bindings, EstimateSerializationError, PyValueError);

fn dragonfruit_error(error: supports::DragonfruitError) -> PyErr {
    match error {
        supports::DragonfruitError::ProjectionWorker(message) => SupportProjectionWorkerError::new_err(message),
        supports::DragonfruitError::Collision(message) => SupportCollisionError::new_err(message),
        supports::DragonfruitError::NoContacts(message) => NoSupportContactsError::new_err(message),
        supports::DragonfruitError::BuildPlateExceeded(message) => BuildPlateExceededError::new_err(message),
        supports::DragonfruitError::InvalidSettings(message) => InvalidSlicerSettingsError::new_err(message),
        supports::DragonfruitError::ModelRead(message) => ModelReadError::new_err(message),
        supports::DragonfruitError::InvalidGeometry(message) => InvalidModelGeometryError::new_err(message),
        supports::DragonfruitError::ModelWrite(message) => ModelWriteError::new_err(message),
        supports::DragonfruitError::ArchiveWrite(message) => SliceArchiveError::new_err(message),
        supports::DragonfruitError::Serialization(message) => EstimateSerializationError::new_err(message),
    }
}

#[pyfunction]
#[pyo3(signature = (files, settings_json, output_mesh=None))]
fn estimate(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, output_mesh: Option<PathBuf>) -> PyResult<String> {
    py.detach(move || -> Result<String, supports::DragonfruitError> {
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
        if files.is_empty() { return Err(supports::DragonfruitError::ModelRead("At least one model is required".into())); }
        let (_, result) = supports::prepare(&files, &settings, output_mesh.as_ref(), false)?;
        serde_json::to_string(&result).map_err(|e| supports::DragonfruitError::Serialization(e.to_string()))
    }).map_err(dragonfruit_error)
}

#[pyfunction]
fn slice(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, job_json: String, output: PathBuf) -> PyResult<String> {
    py.detach(move || -> Result<String, supports::DragonfruitError> {
        if files.is_empty() { return Err(supports::DragonfruitError::ModelRead("At least one model is required".into())); }
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
        let pool = rayon::ThreadPoolBuilder::new().num_threads(settings.threads as usize).build().map_err(|e| supports::DragonfruitError::ProjectionWorker(e.to_string()))?;
        pool.install(|| {
            let (flat, estimate) = supports::prepare(&files, &settings, None, true)?;
            let mut job: SliceJobV3 = serde_json::from_str(&job_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
            job.triangles_xyz = flat;
            job.total_layers = estimate.layers;
            job.model_triangle_count = estimate.model_triangle_count as u32;
            slice_with_progress_v3_to_path(&job, &output, None, None).map_err(|e| supports::DragonfruitError::ArchiveWrite(e.to_string()))?;
            serde_json::to_string(&estimate).map_err(|e| supports::DragonfruitError::Serialization(e.to_string()))
        })
    }).map_err(dragonfruit_error)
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
            number_of_parts: components.iter().copied().collect::<HashSet<_>>().len(),
            manifold: true,
        }).map_err(|e| e.to_string())
    }).map_err(PyValueError::new_err)
}

#[pyfunction]
fn repair_stl(py: Python<'_>, file: PathBuf, output: PathBuf) -> PyResult<usize> {
    py.detach(move || {
        let data = std::fs::read(&file).map_err(|error| ModelReadError::new_err(error.to_string()))?;
        let flat = core_io::decode_binary_stl(&data).map_err(ModelReadError::new_err)?;
        if flat.is_empty() || flat.iter().any(|value| !value.is_finite()) {
            return Err(InvalidModelGeometryError::new_err("Invalid triangle coordinates"));
        }
        let mut repaired = data[..84].to_vec();
        let mut kept = 0u32;
        for (index, triangle) in flat.chunks_exact(9).enumerate() {
            if !supports::degenerate_triangle(triangle) {
                let offset = 84 + index * 50;
                repaired.extend_from_slice(&data[offset..offset + 50]);
                kept += 1;
            }
        }
        if kept == 0 {
            return Err(InvalidModelGeometryError::new_err("Mesh has no non-degenerate triangles"));
        }
        let removed = flat.len() / 9 - kept as usize;
        repaired[80..84].copy_from_slice(&kept.to_le_bytes());
        repaired.extend_from_slice(&data[84 + (flat.len() / 9) * 50..]);
        core_io::write_new_binary_stl(&output, &repaired).map_err(ModelWriteError::new_err)?;
        Ok(removed)
    })
}

#[pyfunction]
fn inspect_build_plate(py: Python<'_>, file: PathBuf, settings_json: String) -> PyResult<String> {
    py.detach(move || {
        let settings: supports::Settings = serde_json::from_str(&settings_json)
            .map_err(|error| InvalidSlicerSettingsError::new_err(error.to_string()))?;
        settings.validate().map_err(InvalidSlicerSettingsError::new_err)?;
        let flat = supports::load_inputs(&[file], &settings).map_err(ModelReadError::new_err)?;
        let bbox = core_io::compute_bbox(&dragonfruit_slicing_engine::geometry::parse_triangles(&flat));
        serde_json::to_string(&supports::inspect_build_plate(&bbox, &settings))
            .map_err(|error| EstimateSerializationError::new_err(error.to_string()))
    })
}

#[pyfunction]
fn inspect_geometry(py: Python<'_>, file: PathBuf) -> PyResult<String> {
    py.detach(move || {
        let flat = if file.extension().and_then(|s| s.to_str()).is_some_and(|s| s.eq_ignore_ascii_case("bin")) {
            core_io::read_positions_bin(&file)
        } else {
            core_io::load_binary_stl(&file)
        }.map_err(ModelReadError::new_err)?;
        if flat.is_empty() || flat.len() % 9 != 0 || flat.iter().any(|value| !value.is_finite()) {
            return Err(InvalidModelGeometryError::new_err("Invalid triangle coordinates"));
        }
        serde_json::to_string(&supports::inspect_geometry(&flat))
            .map_err(|error| EstimateSerializationError::new_err(error.to_string()))
    })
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
    m.add("SupportScanTooLargeError", m.py().get_type::<SupportScanTooLargeError>())?;
    m.add("AmbiguousSupportGeometryError", m.py().get_type::<AmbiguousSupportGeometryError>())?;
    m.add("SupportProjectionWorkerError", m.py().get_type::<SupportProjectionWorkerError>())?;
    m.add("SupportScanMissedComponentError", m.py().get_type::<SupportScanMissedComponentError>())?;
    m.add("SupportLimitExceededError", m.py().get_type::<SupportLimitExceededError>())?;
    m.add("SupportCollisionError", m.py().get_type::<SupportCollisionError>())?;
    m.add("NoSupportContactsError", m.py().get_type::<NoSupportContactsError>())?;
    m.add("BuildPlateExceededError", m.py().get_type::<BuildPlateExceededError>())?;
    m.add("InvalidSlicerSettingsError", m.py().get_type::<InvalidSlicerSettingsError>())?;
    m.add("ModelReadError", m.py().get_type::<ModelReadError>())?;
    m.add("InvalidModelGeometryError", m.py().get_type::<InvalidModelGeometryError>())?;
    m.add("ModelWriteError", m.py().get_type::<ModelWriteError>())?;
    m.add("SliceArchiveError", m.py().get_type::<SliceArchiveError>())?;
    m.add("EstimateSerializationError", m.py().get_type::<EstimateSerializationError>())?;
    m.add_function(wrap_pyfunction!(estimate, m)?)?;
    m.add_function(wrap_pyfunction!(slice, m)?)?;
    m.add_function(wrap_pyfunction!(info, m)?)?;
    m.add_function(wrap_pyfunction!(inspect_geometry, m)?)?;
    m.add_function(wrap_pyfunction!(inspect_build_plate, m)?)?;
    m.add_function(wrap_pyfunction!(repair_stl, m)?)?;
    m.add_function(wrap_pyfunction!(export_project, m)?)?;
    m.add_function(wrap_pyfunction!(preview_layers, m)?)?;
    m.add("__all__", vec!["AmbiguousSupportGeometryError", "BuildPlateExceededError", "EstimateSerializationError", "InvalidModelGeometryError", "InvalidSlicerSettingsError", "ModelReadError", "ModelWriteError", "NoSupportContactsError", "SliceArchiveError", "SupportCollisionError", "SupportLimitExceededError", "SupportProjectionWorkerError", "SupportScanMissedComponentError", "SupportScanTooLargeError", "estimate", "export_project", "info", "inspect_build_plate", "inspect_geometry", "preview_layers", "repair_stl", "slice"])?;
    Ok(())
}
