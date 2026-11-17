#[path = "core/io.rs"]
mod core_io;
#[path = "sla/supports.rs"]
mod supports;
#[path = "sla/layers.rs"]
mod layers;

use dragonfruit_slicing_engine::{engine::slice_with_progress_v3_to_path, SliceJobV3, SlicerV3Error};
use dragonfruit_slicing_engine::encoders::generated_plugin_encoders::ctb_encoder::estimate_print_time;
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
pyo3::create_exception!(bindings, UnsupportedCtbTimingError, PyValueError);
pyo3::create_exception!(bindings, ModelReadError, PyValueError);
pyo3::create_exception!(bindings, InvalidModelGeometryError, PyValueError);
pyo3::create_exception!(bindings, ModelWriteError, PyValueError);
pyo3::create_exception!(bindings, SliceArchiveError, PyValueError);
pyo3::create_exception!(bindings, EstimateSerializationError, PyValueError);
pyo3::create_exception!(bindings, UnsupportedLayerPreviewError, PyValueError);

fn dragonfruit_error(error: supports::DragonfruitError) -> PyErr {
    match error {
        supports::DragonfruitError::ProjectionWorker(message) => SupportProjectionWorkerError::new_err(message),
        supports::DragonfruitError::Collision(message) => SupportCollisionError::new_err(message),
        supports::DragonfruitError::NoContacts(message) => NoSupportContactsError::new_err(message),
        supports::DragonfruitError::BuildPlateExceeded(message) => BuildPlateExceededError::new_err(message),
        supports::DragonfruitError::InvalidSettings(message) => InvalidSlicerSettingsError::new_err(message),
        supports::DragonfruitError::UnsupportedCtbTiming(message) => UnsupportedCtbTimingError::new_err(message),
        supports::DragonfruitError::ModelRead(message) => ModelReadError::new_err(message),
        supports::DragonfruitError::InvalidGeometry(message) => InvalidModelGeometryError::new_err(message),
        supports::DragonfruitError::ModelWrite(message) => ModelWriteError::new_err(message),
        supports::DragonfruitError::ArchiveWrite(message) => SliceArchiveError::new_err(message),
        supports::DragonfruitError::Serialization(message) => EstimateSerializationError::new_err(message),
    }
}

#[pyfunction]
#[pyo3(signature = (files, settings_json, output_mesh=None, job_json=None))]
fn estimate(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, output_mesh: Option<PathBuf>, job_json: Option<String>) -> PyResult<String> {
    py.detach(move || -> Result<String, supports::DragonfruitError> {
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
        if files.is_empty() { return Err(supports::DragonfruitError::ModelRead("At least one model is required".into())); }
        let (flat, mut result) = supports::prepare(&files, &settings, None, output_mesh.is_some())?;
        if let Some(job_json) = job_json {
            let job: SliceJobV3 = serde_json::from_str(&job_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
            if job.output_format == ".ctb" {
                result.estimated_print_time = estimate_print_time(&job, result.layers)
                    .map_err(|e| supports::DragonfruitError::UnsupportedCtbTiming(e.to_string()))?;
            }
        }
        if let Some(path) = output_mesh {
            core_io::write_binary_stl(&path, &flat).map_err(supports::DragonfruitError::ModelWrite)?;
            result.output_mesh = Some(path);
        }
        serde_json::to_string(&result).map_err(|e| supports::DragonfruitError::Serialization(e.to_string()))
    }).map_err(dragonfruit_error)
}

#[pyfunction]
fn validate_settings(settings_json: String) -> PyResult<()> {
    let settings: supports::Settings = serde_json::from_str(&settings_json)
        .map_err(|e| InvalidSlicerSettingsError::new_err(e.to_string()))?;
    settings.validate().map_err(InvalidSlicerSettingsError::new_err)
}

#[pyfunction]
fn fits_build_volume(py: Python<'_>, files: Vec<PathBuf>, settings_json: String) -> PyResult<bool> {
    py.detach(move || -> Result<bool, supports::DragonfruitError> {
        if files.is_empty() { return Err(supports::DragonfruitError::ModelRead("At least one model is required".into())); }
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
        supports::fits_build_volume(&files, &settings)
    }).map_err(dragonfruit_error)
}

#[pyfunction]
fn slice(py: Python<'_>, files: Vec<PathBuf>, settings_json: String, job_json: String, output: PathBuf) -> PyResult<String> {
    py.detach(move || -> Result<String, supports::DragonfruitError> {
        if files.is_empty() { return Err(supports::DragonfruitError::ModelRead("At least one model is required".into())); }
        let settings: supports::Settings = serde_json::from_str(&settings_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
        let pool = rayon::ThreadPoolBuilder::new().num_threads(settings.threads as usize).build().map_err(|e| supports::DragonfruitError::ProjectionWorker(e.to_string()))?;
        pool.install(|| {
            let (flat, mut estimate) = supports::prepare(&files, &settings, None, true)?;
            let mut job: SliceJobV3 = serde_json::from_str(&job_json).map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
            job.triangles_xyz = flat;
            job.total_layers = estimate.layers;
            job.model_triangle_count = estimate.model_triangle_count as u32;
            if job.output_format == ".ctb" {
                estimate.estimated_print_time = estimate_print_time(&job, estimate.layers)
                    .map_err(|e| supports::DragonfruitError::UnsupportedCtbTiming(e.to_string()))?;
                let mut metadata: serde_json::Value = serde_json::from_str(&job.metadata_json)
                    .map_err(|e| supports::DragonfruitError::InvalidSettings(e.to_string()))?;
                let object = metadata.as_object_mut().ok_or_else(||
                    supports::DragonfruitError::InvalidSettings("Metadata must be a JSON object".to_string()))?;
                object.insert("slicerEngineEstimate".to_string(), serde_json::json!({
                    "materialMl": estimate.material_ml,
                    "materialG": estimate.material_g,
                }));
                job.metadata_json = serde_json::to_string(&metadata)
                    .map_err(|e| supports::DragonfruitError::Serialization(e.to_string()))?;
            }
            slice_with_progress_v3_to_path(&job, &output, None, None).map_err(|e| match e {
                SlicerV3Error::UnsupportedCtbTiming(message) => supports::DragonfruitError::UnsupportedCtbTiming(message),
                other => supports::DragonfruitError::ArchiveWrite(other.to_string()),
            })?;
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
            manifold: supports::vertices_manifold(&flat),
        }).map_err(|e| e.to_string())
    }).map_err(PyValueError::new_err)
}

#[pyfunction]
fn inspect_bin(py: Python<'_>, file: PathBuf) -> PyResult<supports::GeometryDiagnostics> {
    py.detach(move || {
        let flat = core_io::read_positions_bin(&file).map_err(ModelReadError::new_err)?;
        if flat.is_empty() || flat.len() % 9 != 0 || flat.iter().any(|value| !value.is_finite()) {
            return Err(InvalidModelGeometryError::new_err("Invalid triangle coordinates"));
        }
        Ok(supports::inspect_geometry(&flat))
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
        dragonfruit_slicing_engine::engine::read_layer_preview_png_by_format_hint(&file, layer, "")
    ).collect::<Result<Vec<_>, _>>()).map_err(|error| match &error {
        SlicerV3Error::UnsupportedOutput(_) => UnsupportedLayerPreviewError::new_err(error.to_string()),
        _ => PyValueError::new_err(error.to_string()),
    })
}

#[pymodule]
fn bindings(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<supports::GeometryDiagnostics>()?;
    m.add("SupportScanTooLargeError", m.py().get_type::<SupportScanTooLargeError>())?;
    m.add("AmbiguousSupportGeometryError", m.py().get_type::<AmbiguousSupportGeometryError>())?;
    m.add("SupportProjectionWorkerError", m.py().get_type::<SupportProjectionWorkerError>())?;
    m.add("SupportScanMissedComponentError", m.py().get_type::<SupportScanMissedComponentError>())?;
    m.add("SupportLimitExceededError", m.py().get_type::<SupportLimitExceededError>())?;
    m.add("SupportCollisionError", m.py().get_type::<SupportCollisionError>())?;
    m.add("NoSupportContactsError", m.py().get_type::<NoSupportContactsError>())?;
    m.add("BuildPlateExceededError", m.py().get_type::<BuildPlateExceededError>())?;
    m.add("InvalidSlicerSettingsError", m.py().get_type::<InvalidSlicerSettingsError>())?;
    m.add("UnsupportedCtbTimingError", m.py().get_type::<UnsupportedCtbTimingError>())?;
    m.add("ModelReadError", m.py().get_type::<ModelReadError>())?;
    m.add("InvalidModelGeometryError", m.py().get_type::<InvalidModelGeometryError>())?;
    m.add("ModelWriteError", m.py().get_type::<ModelWriteError>())?;
    m.add("SliceArchiveError", m.py().get_type::<SliceArchiveError>())?;
    m.add("EstimateSerializationError", m.py().get_type::<EstimateSerializationError>())?;
    m.add("UnsupportedLayerPreviewError", m.py().get_type::<UnsupportedLayerPreviewError>())?;
    m.add_function(wrap_pyfunction!(estimate, m)?)?;
    m.add_function(wrap_pyfunction!(fits_build_volume, m)?)?;
    m.add_function(wrap_pyfunction!(validate_settings, m)?)?;
    m.add_function(wrap_pyfunction!(slice, m)?)?;
    m.add_function(wrap_pyfunction!(info, m)?)?;
    m.add_function(wrap_pyfunction!(inspect_bin, m)?)?;
    m.add_function(wrap_pyfunction!(export_project, m)?)?;
    m.add_function(wrap_pyfunction!(preview_layers, m)?)?;
    m.add("__all__", vec!["AmbiguousSupportGeometryError", "BuildPlateExceededError", "EstimateSerializationError", "GeometryDiagnostics", "InvalidModelGeometryError", "InvalidSlicerSettingsError", "ModelReadError", "ModelWriteError", "NoSupportContactsError", "SliceArchiveError", "SupportCollisionError", "SupportLimitExceededError", "SupportProjectionWorkerError", "SupportScanMissedComponentError", "SupportScanTooLargeError", "UnsupportedCtbTimingError", "UnsupportedLayerPreviewError", "estimate", "export_project", "fits_build_volume", "info", "inspect_bin", "preview_layers", "slice", "validate_settings"])?;
    Ok(())
}
