#include "api.hpp"
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
namespace py = pybind11;
using namespace slicer_engine;
PYBIND11_MODULE(SLICER_ENGINE_MODULE, m)
{
    py::class_<Estimate>(m, "Estimate", py::module_local())
        .def_readonly("material_g", &Estimate::material_g)
        .def_readonly("material_ml", &Estimate::material_ml)
        .def_readonly("estimated_print_time", &Estimate::estimated_print_time)
        .def_readonly("model_material_g", &Estimate::model_material_g)
        .def_readonly("model_material_ml", &Estimate::model_material_ml)
        .def_readonly("support_material_g", &Estimate::support_material_g)
        .def_readonly("support_material_ml", &Estimate::support_material_ml);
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
#ifdef PRUSA
    py::class_<STLDiagnostics>(m, "STLDiagnostics", py::module_local())
        .def_readonly("open_edges", &STLDiagnostics::open_edges)
        .def_readonly("non_manifold_edges", &STLDiagnostics::non_manifold_edges)
        .def_readonly("non_manifold_vertices", &STLDiagnostics::non_manifold_vertices)
        .def_readonly("inconsistent_winding_edges", &STLDiagnostics::inconsistent_winding_edges)
        .def_readonly("degenerate_faces", &STLDiagnostics::degenerate_faces)
        .def_readonly("disconnected", &STLDiagnostics::disconnected)
        .def_readonly("outward_orientation", &STLDiagnostics::outward_orientation);
    m.def("inspect_stl", &inspect_stl, py::call_guard<py::gil_scoped_release>());
#endif
    m.def("run", &run, py::call_guard<py::gil_scoped_release>());
    m.def("info", &info, py::call_guard<py::gil_scoped_release>());
    m.def("export_project", &export_project, py::call_guard<py::gil_scoped_release>());
    std::vector<std::string> exports{
        "Estimate", "ModelInfo", "Result", "export_project", "info", "run"};
#ifdef PRUSA
    exports.insert(exports.end(), {"STLDiagnostics", "inspect_stl"});
#endif
    m.attr("__all__") = exports;
}
