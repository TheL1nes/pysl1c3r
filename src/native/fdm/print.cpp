#include "../core/print.hpp"
#include "libslic3r/GCode.hpp"
#include "libslic3r/Print.hpp"
#ifndef PRUSA
#include <algorithm>
#include <cmath>
#endif
namespace slicer_engine {
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             ConfigurationValidation* validation)
{
    using namespace Slic3r;
    Estimate estimate;
    Print print;
#ifndef PRUSA
    print.set_plate_origin(Vec3d::Zero());
    const auto* printer_model = config.option<ConfigOptionString>("printer_model");
    print.is_BBL_printer() = printer_model && printer_model->value.compare(0, 9, "Bambu Lab") == 0;
#endif
    print.set_status_silent();
    for (auto* object : model.objects) print.auto_assign_extruders(object);
    print.apply(model, config);
#ifndef PRUSA
    auto* matrix_setting = config.option<ConfigOptionFloats>("flush_volumes_matrix");
    const auto* multipliers = config.option<ConfigOptionFloats>("flush_multiplier");
    const auto* colours = config.option<ConfigOptionStrings>("filament_colour");
    const auto used_extruders = print.extruders();
    if (matrix_setting && multipliers && colours && multipliers->size() == 1 && colours->size() > 1) {
        const auto side = static_cast<size_t>(std::sqrt(matrix_setting->size()));
        const auto count = colours->size();
        if (side * side == matrix_setting->size() && side > count &&
            (used_extruders.empty() || *std::max_element(used_extruders.begin(), used_extruders.end()) < count)) {
            std::vector<double> values;
            values.reserve(count * count);
            for (size_t row = 0; row < count; ++row)
                for (size_t col = 0; col < count; ++col)
                    values.push_back(matrix_setting->values[row * side + col]);
            matrix_setting->values = std::move(values);
            print.apply(model, config);
        }
    }
#endif
#ifdef PRUSA
    const std::string error = print.validate();
#else
    std::string error = print.validate().string;
    const auto& matrix = print.config().flush_volumes_matrix.values;
    const auto side = static_cast<size_t>(std::sqrt(matrix.size()));
    const auto extruders = print.extruders();
    if (error.empty() && (side * side != matrix.size() ||
        (!extruders.empty() && *std::max_element(extruders.begin(), extruders.end()) >= side)))
        error = "Purge volume matrix must be square and cover every used filament slot";
#endif
    if (validation) {
        validation->print_checked = true;
        validation->error = error.empty() && print.empty() ? "Empty print" : error;
        return estimate;
    }
    if (!error.empty()) throw std::runtime_error(error);
    if (print.empty()) throw std::runtime_error("Empty print");
    print.process();
    GCodeProcessorResult result;
    if (output.empty()) {
#ifdef PRUSA
        GCodeGenerator generator(&print);
#else
        GCode generator;
#endif
        generator.estimate(&print, result);
    } else print.export_gcode(output, &result);
#ifdef PRUSA
    const auto& stats = print.print_statistics();
    estimate.material_ml = stats.total_extruded_volume / 1000.;
    estimate.material_g = stats.total_weight;
    estimate.estimated_print_time = stats.normal_print_time_seconds;
    for (const auto& [role, volume] : result.print_statistics.volumes_per_role) {
        const double grams = result.print_statistics.used_filaments_per_role.at(role).second;
        if (role == GCodeExtrusionRole::SupportMaterial || role == GCodeExtrusionRole::SupportMaterialInterface) {
            estimate.support_material_ml += volume / 1000.;
            estimate.support_material_g += grams;
        } else if (role >= GCodeExtrusionRole::Perimeter && role <= GCodeExtrusionRole::GapFill) {
            estimate.model_material_ml += volume / 1000.;
            estimate.model_material_g += grams;
        }
    }
#else
    const auto& stats = result.print_statistics;
    auto material = [&](const auto& volumes, double& ml, double& grams) {
        for (const auto& [extruder, volume] : volumes) {
            ml += volume / 1000.;
            grams += volume * result.filament_densities.at(extruder) / 1000.;
        }
    };
    material(stats.total_volumes_per_extruder, estimate.material_ml, estimate.material_g);
    material(stats.model_volumes_per_extruder, estimate.model_material_ml, estimate.model_material_g);
    material(stats.support_volumes_per_extruder, estimate.support_material_ml, estimate.support_material_g);
    for (const auto& [extruder, volume] : stats.total_volumes_per_extruder) {
        const auto model = stats.model_volumes_per_extruder.find(extruder);
        const auto support = stats.support_volumes_per_extruder.find(extruder);
        const double total_ml = volume / 1000.;
        const double model_ml = model == stats.model_volumes_per_extruder.end() ? 0. : model->second / 1000.;
        const double support_ml = support == stats.support_volumes_per_extruder.end() ? 0. : support->second / 1000.;
        const double density = result.filament_densities.at(extruder);
        estimate.filaments.push_back({extruder + 1, total_ml * density, total_ml,
            model_ml * density, model_ml, support_ml * density, support_ml});
    }
    estimate.estimated_print_time = stats.modes[static_cast<size_t>(PrintEstimatedStatistics::ETimeMode::Normal)].time;
#endif
    return estimate;
}
}
