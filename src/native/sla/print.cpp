#include "../core/print.hpp"
#include "libslic3r/SLAPrint.hpp"
namespace slicer_engine {
std::string validate_sla_configuration(Slic3r::DynamicPrintConfig& config)
{
    Slic3r::Model model;
    Slic3r::SLAPrint print;
    print.set_status_silent();
    print.apply(model, config);
    return print.validate();
}

Estimate sla(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             Result* validation_result)
{
    using namespace Slic3r;
    SLAPrint print;
    print.set_status_silent();
    print.apply(model, config);
    const std::string error = print.validate();
    if (validation_result) {
        validation_result->model_checked = true;
        validation_result->validation_error = error.empty() && print.empty() ? "Empty print" : error;
        return {};
    }
    if (!error.empty()) throw std::runtime_error(error);
    if (print.empty()) throw std::runtime_error("Empty print");
    if (output.empty()) {
        PrintBase::TaskParams task;
        task.to_print_step = slapsMergeSlicesAndEval;
        print.set_task(task);
    }
    print.process();
    const double width = config.opt_float("display_width");
    const double height = config.opt_float("display_height");
    for (const auto* object : print.objects()) {
        for (const auto& instance : object->instances()) {
            // Match the instance transform used by SLA slice polygons, retaining printer corrections.
            Transform3d transform = Transform3d::Identity();
            transform.translate(Vec3d(unscale<double>(instance.shift.x()), unscale<double>(instance.shift.y()), 0));
            transform.rotate(Eigen::AngleAxisd(instance.rotation, Vec3d::UnitZ()));
            if (object->is_left_handed()) transform.scale(Vec3d(-1, 1, 1));
            for (const auto* mesh : {&object->support_mesh(), &object->pad_mesh()}) {
                for (const auto& vertex : mesh->its.vertices) {
                    const Vec3d position = transform * vertex.cast<double>();
                    if (position.x() < -EPSILON || position.y() < -EPSILON ||
                        position.x() > width + EPSILON || position.y() > height + EPSILON)
                        throw PlacementError("Supports or pad do not fit the SLA display");
                }
            }
        }
    }
    if (!output.empty()) print.export_print(output);
    const auto& stats = print.print_statistics();
    const double density = print.material_config().material_density.value;
    Estimate result;
    result.model_material_ml = stats.objects_used_material / 1000.;
    result.support_material_ml = stats.support_used_material / 1000.;
    result.model_material_g = result.model_material_ml * density;
    result.support_material_g = result.support_material_ml * density;
    result.material_ml = result.model_material_ml + result.support_material_ml;
    result.material_g = result.model_material_g + result.support_material_g;
    result.estimated_print_time = stats.estimated_print_time;
    return result;
}
}
