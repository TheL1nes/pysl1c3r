#include "../core/print.hpp"
#include "libslic3r/GCode.hpp"
#include "libslic3r/Print.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#ifndef PRUSA
#include "libslic3r/Exception.hpp"
namespace Slic3r {
PrintRegionConfig region_config_from_model_volume(const PrintRegionConfig&, const DynamicPrintConfig*,
                                                  const ModelVolume&, size_t, std::vector<int>&);
}
#endif
namespace slicer_engine {
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             Result* validation_result)
{
    using namespace Slic3r;
    Estimate estimate;
    Print print;
#ifndef PRUSA
    print.set_plate_origin(Vec3d::Zero());
    const auto& printer_model = config.opt_string("printer_model");
    const auto& printer_name = config.opt_string("printer_settings_id");
    const auto& identity = printer_model.empty() ? printer_name : printer_model;
    const std::string prefix = "Bambu Lab";
    print.is_BBL_printer() = identity.compare(0, prefix.size(), prefix) == 0;
#endif
    print.set_status_silent();
    for (auto* object : model.objects) print.auto_assign_extruders(object);
#ifndef PRUSA
    try {
        const auto filament_count = config.option<ConfigOptionFloats>("filament_diameter")->size();
        PrintRegionConfig defaults;
        defaults.apply(config, true);
        std::vector<int> variants;
        const auto validate_region = [filament_count](const PrintRegionConfig& region) {
            for (const auto& [name, slot] : {
                std::pair{"sparse_infill_filament_id", region.sparse_infill_filament_id.value},
                std::pair{"internal_solid_filament_id", region.internal_solid_filament_id.value},
                std::pair{"top_surface_filament_id", region.top_surface_filament_id.value},
                std::pair{"bottom_surface_filament_id", region.bottom_surface_filament_id.value},
                std::pair{"outer_wall_filament_id", region.outer_wall_filament_id.value},
                std::pair{"inner_wall_filament_id", region.inner_wall_filament_id.value},
            })
                if (slot > 0 && static_cast<size_t>(slot) > filament_count)
                    throw std::invalid_argument(std::string(name) + " references unavailable filament slot " + std::to_string(slot));
        };
        const auto unbounded = static_cast<size_t>(std::numeric_limits<int>::max());
        for (const auto* object : model.objects) {
            if (std::none_of(object->instances.begin(), object->instances.end(),
                             [](const auto* instance) { return instance->is_printable(); })) continue;
            for (const char* name : {"support_filament", "support_interface_filament"}) {
                const auto* slot = object->config.option(name);
                if (slot && slot->getInt() > 0 && static_cast<size_t>(slot->getInt()) > filament_count)
                    throw std::invalid_argument(std::string(name) + " references unavailable filament slot " + std::to_string(slot->getInt()));
            }
            for (const auto* part : object->volumes) {
                if (!part->is_model_part()) continue;
                std::vector<PrintRegionConfig> regions;
                regions.push_back(region_config_from_model_volume(defaults, nullptr, *part, unbounded, variants));
                for (const auto& range : object->layer_config_ranges)
                    regions.push_back(region_config_from_model_volume(defaults, &range.second.get(), *part, unbounded, variants));
                for (const auto& region : regions) validate_region(region);
                for (const auto* modifier : object->volumes) {
                    if (!modifier->is_modifier()) continue;
                    const auto part_bounds = part->mesh().transformed_bounding_box(part->get_matrix());
                    const auto modifier_bounds = modifier->mesh().transformed_bounding_box(modifier->get_matrix());
                    if (part_bounds.intersects(modifier_bounds))
                        for (const auto& region : regions)
                            validate_region(region_config_from_model_volume(region, nullptr, *modifier, unbounded, variants));
                }
            }
        }
    } catch (const std::invalid_argument& error) {
        if (validation_result) {
            validation_result->validation_error = error.what();
            return estimate;
        }
        throw OrcaConfigurationError(error.what());
    }
    print.apply(model, config);
    const auto& matrix = print.config().flush_volumes_matrix.values;
    const auto head_count = print.config().flush_multiplier.size();
    const auto per_head = head_count ? matrix.size() / head_count : 0;
    const auto matrix_side = static_cast<size_t>(std::sqrt(per_head));
    const auto colour_count = print.config().filament_colour.size();
    const auto extruders = print.extruders();
    if (head_count == 0 || matrix.size() % head_count != 0 || matrix_side * matrix_side != per_head ||
        (colour_count > 1 && matrix_side != colour_count) ||
        (!extruders.empty() && *std::max_element(extruders.begin(), extruders.end()) >= matrix_side)) {
        if (validation_result) {
            validation_result->validation_error = "Purge volume matrix must be square and cover every used filament slot";
            return estimate;
        }
        throw OrcaConfigurationError("Purge volume matrix must be square and cover every used filament slot");
    }
#endif
#ifdef PRUSA
    print.apply(model, config);
    const std::string error = print.validate();
#else
    const std::string error = print.validate().string;
#endif
    if (validation_result) {
        validation_result->model_checked = true;
        validation_result->validation_error = error.empty() && print.empty() ? "Empty print" : error;
        return estimate;
    }
    if (!error.empty()) throw std::runtime_error(error);
    if (print.empty()) throw std::runtime_error("Empty print");
    GCodeProcessorResult result;
#ifndef PRUSA
    try {
#endif
    print.process();
    if (output.empty()) {
#ifdef PRUSA
        GCodeGenerator generator(&print);
#else
        GCode generator;
#endif
        generator.estimate(&print, result);
    } else print.export_gcode(output, &result);
#ifndef PRUSA
    } catch (const PlaceholderParserError& error) {
        throw GCodeTemplateError(error.what());
    } catch (const SlicingErrors& errors) {
        std::string message;
        for (const auto& error : errors.errors_) {
            if (!message.empty()) message += "\n";
            message += error.what();
        }
        throw SlicingObjectsError(message.empty() ? errors.what() : message);
    }
#endif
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
    for (const auto& [extruder, total_volume] : stats.total_volumes_per_extruder) {
        const auto model = stats.model_volumes_per_extruder.find(extruder);
        const auto support = stats.support_volumes_per_extruder.find(extruder);
        const auto flush = stats.flush_per_filament.find(extruder);
        const auto wipe_tower = stats.wipe_tower_volumes_per_extruder.find(extruder);
        const double total_ml = total_volume / 1000.;
        const double model_ml = model == stats.model_volumes_per_extruder.end() ? 0. : model->second / 1000.;
        const double support_ml = support == stats.support_volumes_per_extruder.end() ? 0. : support->second / 1000.;
        const double flush_ml = flush == stats.flush_per_filament.end() ? 0. : flush->second / 1000.;
        const double wipe_tower_ml = wipe_tower == stats.wipe_tower_volumes_per_extruder.end() ? 0. : wipe_tower->second / 1000.;
        const double density = result.filament_densities.at(extruder);
        estimate.filaments.push_back({extruder, total_ml * density, total_ml,
                                     model_ml * density, model_ml, support_ml * density, support_ml,
                                     flush_ml * density, flush_ml, wipe_tower_ml * density, wipe_tower_ml});
    }
    estimate.estimated_print_time = stats.modes[static_cast<size_t>(PrintEstimatedStatistics::ETimeMode::Normal)].time;
#endif
    return estimate;
}
}
