#include "api.hpp"
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
namespace py = pybind11;
using namespace slicer_engine;
PYBIND11_MODULE(SLICER_ENGINE_MODULE, m)
{
    py::register_local_exception<PlacementError>(m, "PlacementError", PyExc_Exception);
    py::class_<STLDiagnostics>(m, "STLDiagnostics", py::module_local())
        .def_readonly("open_edges", &STLDiagnostics::open_edges)
        .def_readonly("non_manifold_edges", &STLDiagnostics::non_manifold_edges)
        .def_readonly("non_manifold_vertices", &STLDiagnostics::non_manifold_vertices)
        .def_readonly("inconsistent_winding_edges", &STLDiagnostics::inconsistent_winding_edges)
        .def_readonly("degenerate_faces", &STLDiagnostics::degenerate_faces)
        .def_readonly("disconnected", &STLDiagnostics::disconnected)
        .def_readonly("outward_orientation", &STLDiagnostics::outward_orientation)
        .def_readonly("self_intersections", &STLDiagnostics::self_intersections);
#ifndef PRUSA
    py::class_<ModelPartDiagnostics>(m, "ModelPartDiagnostics", py::module_local())
        .def_readonly("object_index", &ModelPartDiagnostics::object_index)
        .def_readonly("object_name", &ModelPartDiagnostics::object_name)
        .def_readonly("part_index", &ModelPartDiagnostics::part_index)
        .def_readonly("part_name", &ModelPartDiagnostics::part_name)
        .def_readonly("geometry", &ModelPartDiagnostics::geometry);
    py::class_<ModelGeometryDiagnostics>(m, "ModelGeometryDiagnostics", py::module_local())
        .def_readonly("parts", &ModelGeometryDiagnostics::parts)
        .def_readonly("placed_surface_intersections", &ModelGeometryDiagnostics::placed_surface_intersections);
    m.def("inspect_model_geometry", &inspect_model_geometry, py::arg("file"), py::arg("check_self_intersections") = true,
          py::arg("check_placed_surfaces") = false,
          py::call_guard<py::gil_scoped_release>());
#endif
#ifdef PRUSA
    py::register_exception<PlateNotFoundError>(m, "PlateNotFoundError", PyExc_Exception);
    py::register_exception<PlateArrangementUnsupportedError>(m, "PlateArrangementUnsupportedError", PyExc_Exception);
    m.def("inspect_stl", &inspect_stl, py::arg("file"), py::arg("check_self_intersections") = true,
          py::call_guard<py::gil_scoped_release>());
    py::class_<STLRepairStats>(m, "STLRepairStats", py::module_local())
        .def_readonly("edges_fixed", &STLRepairStats::edges_fixed)
        .def_readonly("degenerate_facets", &STLRepairStats::degenerate_facets)
        .def_readonly("facets_removed", &STLRepairStats::facets_removed)
        .def_readonly("facets_reversed", &STLRepairStats::facets_reversed)
        .def_readonly("backwards_edges", &STLRepairStats::backwards_edges);
    m.def("repair_stl", &repair_stl, py::call_guard<py::gil_scoped_release>());
    m.def("prusa_plate_objects", &prusa_plate_objects, py::arg("file"), py::arg("options_json"),
          py::arg("profiles"), py::arg("technology"), py::arg("plate_id"), py::pos_only(), py::call_guard<py::gil_scoped_release>());
    m.def("validate_prusa_configuration", &validate_prusa_configuration, py::call_guard<py::gil_scoped_release>());
    py::class_<ProfileCompatibility>(m, "ProfileCompatibility", py::module_local())
        .def_readonly("errors", &ProfileCompatibility::errors)
        .def_readonly("checked", &ProfileCompatibility::checked);
    m.def("check_prusa_profile_compatibility", &check_prusa_profile_compatibility, py::call_guard<py::gil_scoped_release>());
    m.def("fits_prusa_build_volume", &fits_prusa_build_volume, py::arg("file"), py::arg("options_json"),
          py::arg("profiles"), py::arg("technology"), py::arg("transforms_json") = "{}", py::arg("plate_id") = 0,
          py::pos_only(), py::call_guard<py::gil_scoped_release>());
    py::class_<GCodeMove>(m, "GCodeMove", py::module_local())
        .def_readonly("layer", &GCodeMove::layer)
        .def_readonly("tool", &GCodeMove::tool)
        .def_readonly("extrusion", &GCodeMove::extrusion)
        .def_property_readonly("start", [](const GCodeMove& move) { return py::make_tuple(move.start[0], move.start[1], move.start[2]); })
        .def_property_readonly("end", [](const GCodeMove& move) { return py::make_tuple(move.end[0], move.end[1], move.end[2]); });
    m.def("read_gcode_moves", &read_gcode_moves, py::call_guard<py::gil_scoped_release>());
#endif
    py::class_<FilamentUsage>(m, "FilamentUsage", py::module_local())
        .def_readonly("extruder", &FilamentUsage::extruder)
        .def_readonly("material_g", &FilamentUsage::material_g)
        .def_readonly("material_ml", &FilamentUsage::material_ml)
        .def_readonly("model_material_g", &FilamentUsage::model_material_g)
        .def_readonly("model_material_ml", &FilamentUsage::model_material_ml)
        .def_readonly("support_material_g", &FilamentUsage::support_material_g)
        .def_readonly("support_material_ml", &FilamentUsage::support_material_ml)
        .def_readonly("flush_material_g", &FilamentUsage::flush_material_g)
        .def_readonly("flush_material_ml", &FilamentUsage::flush_material_ml)
        .def_readonly("wipe_tower_material_g", &FilamentUsage::wipe_tower_material_g)
        .def_readonly("wipe_tower_material_ml", &FilamentUsage::wipe_tower_material_ml);
    py::class_<Estimate>(m, "Estimate", py::module_local())
        .def_readonly("material_g", &Estimate::material_g)
        .def_readonly("material_ml", &Estimate::material_ml)
        .def_readonly("estimated_print_time", &Estimate::estimated_print_time)
        .def_readonly("model_material_g", &Estimate::model_material_g)
        .def_readonly("model_material_ml", &Estimate::model_material_ml)
        .def_readonly("support_material_g", &Estimate::support_material_g)
        .def_readonly("support_material_ml", &Estimate::support_material_ml)
        .def_readonly("filaments", &Estimate::filaments);
    py::class_<Result>(m, "Result", py::module_local())
        .def_readonly("estimate", &Result::estimate)
        .def_readonly("output_path", &Result::output_path)
        .def_readonly("settings_json", &Result::settings_json)
        .def_readonly("validation_error", &Result::validation_error)
        .def_readonly("model_checked", &Result::model_checked)
        .def_readonly("calculation_time", &Result::calculation_time);
    py::class_<ModelInfo>(m, "ModelInfo", py::module_local())
        .def_readonly("min_x", &ModelInfo::min_x).def_readonly("min_y", &ModelInfo::min_y).def_readonly("min_z", &ModelInfo::min_z)
        .def_readonly("max_x", &ModelInfo::max_x).def_readonly("max_y", &ModelInfo::max_y).def_readonly("max_z", &ModelInfo::max_z)
        .def_readonly("volume", &ModelInfo::volume).def_readonly("number_of_facets", &ModelInfo::number_of_facets)
        .def_readonly("number_of_parts", &ModelInfo::number_of_parts).def_readonly("manifold", &ModelInfo::manifold);
#ifndef PRUSA
    py::class_<MaterialAssignment>(m, "MaterialAssignment", py::module_local())
        .def(py::init([](size_t object_index, std::optional<size_t> part_index, size_t filament_slot) {
            return MaterialAssignment{object_index, part_index, filament_slot};
        }), py::arg("object_index"), py::arg("part_index"), py::arg("filament_slot"));
#endif
    m.def("run", &run, py::arg("files"), py::arg("options_json"), py::arg("profiles"),
        py::arg("transforms_json"), py::arg("technology"), py::arg("output_path"),
        py::arg("resources"), py::arg("threads"), py::arg("release_memory"), py::arg("plate_id") = 0,
        py::arg("filament_count") = 0, py::arg("validate_only") = false,
#ifndef PRUSA
        py::arg("material_assignments") = std::vector<MaterialAssignment>{},
#endif
        py::call_guard<py::gil_scoped_release>());
    m.def("info", &info, py::call_guard<py::gil_scoped_release>());
#ifndef PRUSA
    m.def("resolve_orca_preset", &resolve_orca_preset, py::call_guard<py::gil_scoped_release>());
    m.def("resolve_orca_bed_type", &resolve_orca_bed_type, py::call_guard<py::gil_scoped_release>());
    py::register_local_exception<GCodeTemplateError>(m, "GCodeTemplateError", PyExc_Exception);
    py::register_local_exception<SlicingObjectsError>(m, "SlicingObjectsError", PyExc_Exception);
    py::register_local_exception<OrcaConfigurationError>(m, "OrcaConfigurationError", PyExc_Exception);
    py::register_local_exception<PreviewObjectNotFoundError>(m, "PreviewObjectNotFoundError", PyExc_Exception);
    py::register_local_exception<PreviewInstanceNotFoundError>(m, "PreviewInstanceNotFoundError", PyExc_Exception);
    py::class_<PreparedMesh>(m, "PreparedMesh", py::module_local())
        .def_readonly("info", &PreparedMesh::info)
        .def_readonly("transform", &PreparedMesh::transform);
    m.def("info_plate", &info_plate, py::call_guard<py::gil_scoped_release>());
    m.def("fits_orca_build_volume", &fits_orca_build_volume, py::arg("file"), py::arg("options_json"),
          py::arg("profiles"), py::arg("filament_count"), py::arg("transforms_json") = "{}",
          py::arg("plate_id") = 0, py::pos_only(), py::call_guard<py::gil_scoped_release>());
    m.def("validate_orca_configuration", &validate_orca_configuration, py::call_guard<py::gil_scoped_release>());
    py::class_<ProfileCompatibility>(m, "ProfileCompatibility", py::module_local())
        .def_readonly("errors", &ProfileCompatibility::errors)
        .def_readonly("checked", &ProfileCompatibility::checked);
    m.def("check_orca_profile_compatibility", &check_orca_profile_compatibility, py::call_guard<py::gil_scoped_release>());
    m.def("prepare_mesh", &prepare_mesh, py::call_guard<py::gil_scoped_release>());
    py::class_<PreviewPart>(m, "PreviewPart", py::module_local())
        .def_readonly("part_index", &PreviewPart::part_index)
        .def_readonly("name", &PreviewPart::name)
        .def_readonly("role", &PreviewPart::role);
    py::class_<PreviewObject>(m, "PreviewObject", py::module_local())
        .def_readonly("object_index", &PreviewObject::object_index)
        .def_readonly("name", &PreviewObject::name)
        .def_readonly("instance_count", &PreviewObject::instance_count)
        .def_readonly("parts", &PreviewObject::parts);
    m.def("list_preview_objects", &list_preview_objects, py::call_guard<py::gil_scoped_release>());
    m.def("render_model_pixels", [](const std::string& file, int width, int height,
                                    const std::string& view, const std::array<int, 4>& background, int plate_id,
                                    std::optional<size_t> object_index, std::optional<size_t> instance_index) {
        std::string pixels;
        {
            py::gil_scoped_release release;
            pixels = render_model_pixels(file, width, height, view, background, plate_id, object_index, instance_index);
        }
        return py::bytes(pixels);
    });
#endif
    m.def("export_project", &export_project, py::call_guard<py::gil_scoped_release>());
    std::vector<std::string> exports{"Estimate", "FilamentUsage", "ModelInfo", "Result", "export_project", "info", "run"};
    exports.push_back("PlacementError");
    exports.push_back("STLDiagnostics");
#ifdef PRUSA
    exports.push_back("PlateNotFoundError");
    exports.push_back("PlateArrangementUnsupportedError");
    exports.push_back("GCodeMove");
    exports.push_back("read_gcode_moves");
    exports.push_back("inspect_stl");
    exports.push_back("STLRepairStats");
    exports.push_back("repair_stl");
    exports.push_back("prusa_plate_objects");
    exports.push_back("fits_prusa_build_volume");
    exports.push_back("validate_prusa_configuration");
    exports.push_back("ProfileCompatibility");
    exports.push_back("check_prusa_profile_compatibility");
#else
    exports.push_back("ModelPartDiagnostics");
    exports.push_back("ModelGeometryDiagnostics");
    exports.push_back("inspect_model_geometry");
    exports.push_back("resolve_orca_preset");
    exports.push_back("resolve_orca_bed_type");
    exports.push_back("GCodeTemplateError");
    exports.push_back("SlicingObjectsError");
    exports.push_back("OrcaConfigurationError");
    exports.push_back("MaterialAssignment");
    exports.push_back("PreviewObjectNotFoundError");
    exports.push_back("PreviewInstanceNotFoundError");
    exports.push_back("info_plate");
    exports.push_back("fits_orca_build_volume");
    exports.push_back("validate_orca_configuration");
    exports.push_back("ProfileCompatibility");
    exports.push_back("check_orca_profile_compatibility");
    exports.push_back("PreparedMesh");
    exports.push_back("prepare_mesh");
    exports.push_back("render_model_pixels");
    exports.push_back("PreviewObject");
    exports.push_back("PreviewPart");
    exports.push_back("list_preview_objects");
#endif
    m.attr("__all__") = exports;
}
