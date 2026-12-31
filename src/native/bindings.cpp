#include "api.hpp"
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#if defined(_WIN32) && !defined(PRUSA)
#include <OSD_ThreadPool.hxx>
#endif
namespace py = pybind11;
using namespace slicer_engine;
PYBIND11_MODULE(SLICER_ENGINE_MODULE, m)
{
#if defined(_WIN32) && !defined(PRUSA)
    // Stop OCCT workers before Windows unloads its DLLs under the loader lock.
    if (Py_AtExit([] { OSD_ThreadPool::DefaultPool(1)->Init(1); }) != 0)
        throw std::runtime_error("Failed to register OCCT shutdown");
#endif
#ifdef PRUSA
    m.def("render_gcode_layer", [](const std::string& file, const std::vector<unsigned int>& layers, int width, int height, const std::string& palette, const std::string& view, const std::vector<std::string>& roles, bool travel, bool overlay) {
        GCodePreview preview;
        {
            py::gil_scoped_release release;
            preview = render_gcode_layer(file, layers, width, height, palette, view, roles, travel, overlay);
        }
        py::list images;
        for (const auto& png : preview.images) images.append(py::bytes(png));
        return py::make_tuple(images, preview.legend, preview.lengths);
    });
#endif
    py::register_local_exception<PlacementError>(m, "PlacementError", PyExc_Exception);
#ifndef PRUSA
    m.attr("GCODE_3MF") = true;
    py::class_<OrcaWarning>(m, "OrcaWarning", py::module_local())
        .def_readonly("level", &OrcaWarning::level)
        .def_readonly("message", &OrcaWarning::message)
        .def_readonly("code", &OrcaWarning::code)
        .def_property_readonly("source", [](const OrcaWarning&) { return "native"; });
    py::class_<FilamentUsage>(m, "FilamentUsage", py::module_local())
        .def_readonly("filament_slot", &FilamentUsage::filament_slot)
        .def_readonly("material_g", &FilamentUsage::material_g).def_readonly("material_ml", &FilamentUsage::material_ml)
        .def_readonly("model_material_g", &FilamentUsage::model_material_g).def_readonly("model_material_ml", &FilamentUsage::model_material_ml)
        .def_readonly("support_material_g", &FilamentUsage::support_material_g).def_readonly("support_material_ml", &FilamentUsage::support_material_ml);
#endif
    py::class_<Estimate>(m, "Estimate", py::module_local())
        .def_readonly("material_g", &Estimate::material_g)
        .def_readonly("material_ml", &Estimate::material_ml)
        .def_readonly("estimated_print_time", &Estimate::estimated_print_time)
        .def_readonly("model_material_g", &Estimate::model_material_g)
        .def_readonly("model_material_ml", &Estimate::model_material_ml)
        .def_readonly("support_material_g", &Estimate::support_material_g)
        .def_readonly("support_material_ml", &Estimate::support_material_ml)
#ifndef PRUSA
        .def_readonly("warnings", &Estimate::warnings)
        .def_readonly("filaments", &Estimate::filaments)
#endif
        ;
    py::class_<Result>(m, "Result", py::module_local())
        .def_readonly("estimate", &Result::estimate)
        .def_readonly("output_path", &Result::output_path)
        .def_readonly("settings_json", &Result::settings_json)
        .def_readonly("calculation_time", &Result::calculation_time);
    py::class_<ModelInfo>(m, "ModelInfo", py::module_local())
        .def_readonly("min_x", &ModelInfo::min_x).def_readonly("min_y", &ModelInfo::min_y).def_readonly("min_z", &ModelInfo::min_z)
        .def_readonly("max_x", &ModelInfo::max_x).def_readonly("max_y", &ModelInfo::max_y).def_readonly("max_z", &ModelInfo::max_z)
        .def_readonly("volume", &ModelInfo::volume).def_readonly("number_of_facets", &ModelInfo::number_of_facets)
        .def_readonly("number_of_parts", &ModelInfo::number_of_parts).def_readonly("manifold", &ModelInfo::manifold);
    py::class_<GeometryDiagnostics>(m, "GeometryDiagnostics", py::module_local())
        .def_readonly("open_edges", &GeometryDiagnostics::open_edges)
        .def_readonly("non_manifold_edges", &GeometryDiagnostics::non_manifold_edges)
        .def_readonly("non_manifold_vertices", &GeometryDiagnostics::non_manifold_vertices)
        .def_readonly("inconsistent_winding_edges", &GeometryDiagnostics::inconsistent_winding_edges)
        .def_readonly("degenerate_faces", &GeometryDiagnostics::degenerate_faces)
        .def_readonly("disconnected", &GeometryDiagnostics::disconnected)
        .def_readonly("outward_orientation", &GeometryDiagnostics::outward_orientation);
    m.def("inspect_geometry", &inspect_geometry, py::call_guard<py::gil_scoped_release>());
    py::class_<STLRepairStats>(m, "STLRepairStats", py::module_local())
        .def_readonly("edges_fixed", &STLRepairStats::edges_fixed)
        .def_readonly("degenerate_facets", &STLRepairStats::degenerate_facets)
        .def_readonly("facets_removed", &STLRepairStats::facets_removed)
        .def_readonly("facets_reversed", &STLRepairStats::facets_reversed)
        .def_readonly("backwards_edges", &STLRepairStats::backwards_edges);
    m.def("repair_stl", &repair_stl, py::call_guard<py::gil_scoped_release>());
    py::class_<ConfigurationValidation>(m, "ConfigurationValidation", py::module_local())
        .def_readonly("fits", &ConfigurationValidation::fits)
        .def_readonly("model_checked", &ConfigurationValidation::model_checked)
        .def_readonly("print_checked", &ConfigurationValidation::print_checked)
        .def_readonly("error", &ConfigurationValidation::error);
#ifndef PRUSA
    py::class_<MaterialAssignment>(m, "MaterialAssignment", py::module_local())
        .def(py::init([](size_t object_index, std::optional<size_t> part_index, size_t filament_slot) {
            return MaterialAssignment{object_index, part_index, filament_slot};
        }));
    m.def("validate_configuration", &validate_configuration, py::arg("files"), py::arg("options_json"), py::arg("profiles"),
        py::arg("transforms_json"), py::arg("technology"), py::arg("resources"), py::arg("threads"), py::arg("release_memory"),
        py::arg("filament_count") = 0, py::arg("assignments") = std::vector<MaterialAssignment>{}, py::arg("plate_id") = 0,
        py::arg("plate_instances") = std::vector<std::vector<size_t>>{}, py::arg("priority_profiles") = std::vector<size_t>{},
        py::arg("filament_option_keys") = std::vector<std::string>{}, py::call_guard<py::gil_scoped_release>());
#else
    m.def("validate_configuration", &validate_configuration, py::arg("files"), py::arg("options_json"), py::arg("profiles"),
        py::arg("transforms_json"), py::arg("technology"), py::arg("resources"), py::arg("threads"), py::arg("release_memory"),
        py::arg("plate_id") = 0, py::arg("priority_profiles") = std::vector<size_t>{}, py::call_guard<py::gil_scoped_release>());
#endif
    py::class_<ProfileCompatibility>(m, "ProfileCompatibility", py::module_local())
        .def_readonly("checked", &ProfileCompatibility::checked)
        .def_readonly("errors", &ProfileCompatibility::errors);
    m.def("check_profile_compatibility", &check_profile_compatibility, py::call_guard<py::gil_scoped_release>());
#ifndef PRUSA
    m.def("run", &run, py::arg("files"), py::arg("options_json"), py::arg("profiles"), py::arg("transforms_json"),
        py::arg("technology"), py::arg("output_path"), py::arg("resources"), py::arg("threads"), py::arg("release_memory"),
        py::arg("filament_count") = 0, py::arg("assignments") = std::vector<MaterialAssignment>{}, py::arg("plate_id") = 0,
        py::arg("plate_instances") = std::vector<std::vector<size_t>>{}, py::arg("priority_profiles") = std::vector<size_t>{},
        py::arg("filament_option_keys") = std::vector<std::string>{}, py::call_guard<py::gil_scoped_release>());
#else
    m.def("run", &run, py::arg("files"), py::arg("options_json"), py::arg("profiles"), py::arg("transforms_json"),
        py::arg("technology"), py::arg("output_path"), py::arg("resources"), py::arg("threads"), py::arg("release_memory"),
        py::arg("plate_id") = 0, py::arg("priority_profiles") = std::vector<size_t>{}, py::call_guard<py::gil_scoped_release>());
#endif
    m.def("info", &info, py::call_guard<py::gil_scoped_release>());
#ifndef PRUSA
    m.def("render_model_png", [](const std::string& file, int width, int height,
                                 const std::string& view, const std::array<int, 4>& background,
                                 const std::array<int, 3>& model_color, bool material_colors,
                                 const std::vector<std::string>& material_palette, bool prusa_project) {
        std::string png;
        {
            py::gil_scoped_release release;
            png = render_model_png(file, width, height, view, background, model_color, material_colors, material_palette, prusa_project);
        }
        return py::bytes(png);
    }, py::arg("file"), py::arg("width"), py::arg("height"), py::arg("view"),
       py::arg("background"), py::arg("model_color"), py::arg("material_colors") = false,
       py::arg("material_palette") = std::vector<std::string>{}, py::arg("prusa_project") = false);
    py::class_<PreparedMesh>(m, "PreparedMesh", py::module_local())
        .def_readonly("info", &PreparedMesh::info)
        .def_readonly("transform", &PreparedMesh::transform);
    m.def("prepare_mesh", &prepare_mesh, py::call_guard<py::gil_scoped_release>());
#endif
    m.def("export_project", &export_project, py::call_guard<py::gil_scoped_release>());
    m.def("create_project", &create_project, py::call_guard<py::gil_scoped_release>());
    std::vector<std::string> exports{
        "Estimate", "ModelInfo", "Result", "create_project", "export_project", "info", "run"};
    exports.insert(exports.end(), {"GeometryDiagnostics", "inspect_geometry"});
    exports.insert(exports.end(), {"STLRepairStats", "repair_stl"});
    exports.insert(exports.end(), {"ConfigurationValidation", "validate_configuration"});
    exports.insert(exports.end(), {"ProfileCompatibility", "check_profile_compatibility"});
    exports.push_back("PlacementError");
#ifdef PRUSA
    exports.push_back("render_gcode_layer");
#endif
#ifndef PRUSA
    exports.push_back("MaterialAssignment");
    exports.push_back("FilamentUsage");
    exports.push_back("render_model_png");
    exports.push_back("PreparedMesh");
    exports.push_back("prepare_mesh");
#endif
    m.attr("__all__") = exports;
}
