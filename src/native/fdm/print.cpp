#include "../core/print.hpp"
#include "libslic3r/GCode.hpp"
#include "libslic3r/Print.hpp"
#ifndef PRUSA
#include "libslic3r/Format/bbs_3mf.hpp"
#include "libslic3r/Utils.hpp"
#include <filesystem>
#include <algorithm>
#include <cmath>
#endif
namespace slicer_engine {
#ifndef PRUSA
void recenter_plate(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const Slic3r::BoundingBoxf& bed)
{
    using namespace Slic3r;
    const int width = bed.size().x(), depth = bed.size().y();
    BoundingBoxf3 bounds;
    size_t instance_count = 0;
    for (const auto* object : model.objects)
        for (const auto* instance : object->instances) {
            bounds.merge(object->instance_bounding_box(*instance));
            if (instance->printable) ++instance_count;
        }
    if (!bounds.defined) throw std::invalid_argument("Plate geometry is unavailable");
    const size_t index = size_t(model.curr_plate_index);
    auto* xs = config.option<ConfigOptionFloats>("wipe_tower_x");
    auto* ys = config.option<ConfigOptionFloats>("wipe_tower_y");
    if (xs && ys && !xs->empty() && !ys->empty()) {
        if (xs->size() <= index) xs->values.resize(index + 1, xs->values.front());
        if (ys->size() <= index) ys->values.resize(index + 1, ys->values.front());
        Print print;
        print.set_plate_origin(Vec3d::Zero());
        print.set_plate_index(model.curr_plate_index);
        const auto* printer_model = config.option<ConfigOptionString>("printer_model");
        print.is_BBL_printer() = printer_model && printer_model->value.compare(0, 9, "Bambu Lab") == 0;
        for (auto* object : model.objects) print.auto_assign_extruders(object);
        print.apply(model, config);
        const auto extruders = print.extruders(true);
        if (!print.config().belt_printer.value && instance_count &&
            (print.config().print_sequence.value != PrintSequence::ByObject || instance_count == 1) &&
            (extruders.size() > 1 || print.enable_timelapse_print())) {
            const auto& tower = print.wipe_tower_data(extruders.size());
            const double x = xs->get_at(index), y = ys->get_at(index);
            bounds.merge(Vec3d(x - tower.brim_width, y, 0));
            bounds.merge(Vec3d(x + tower.width + tower.brim_width, y + tower.depth, 0));
        }
    }
    Vec2d center = bed.min + Vec2d(width / 2., depth / 2.);
    Vec2d shared_center = Vec2d::Zero();
    bool has_shared_area = false;
    const auto* areas = config.option<ConfigOptionPointsGroups>("extruder_printable_area");
    const auto* heights = config.option<ConfigOptionFloatsNullable>("extruder_printable_height");
    if (areas && heights && !areas->values.empty() && areas->values.size() == heights->values.size()) {
        BoundingBox shared({int(bed.min.x()), int(bed.min.y())}, {int(bed.max.x()), int(bed.max.y())});
        for (const auto& area : areas->values) {
            BoundingBox extruder;
            for (const auto& point : area) extruder.merge({point.x(), point.y()});
            shared.min = shared.min.cwiseMax(extruder.min);
            shared.max = shared.max.cwiseMin(extruder.max);
        }
        shared_center = shared.center().cast<double>();
        has_shared_area = true;
    }
    if (const auto* excluded = config.option<ConfigOptionPoints>("bed_exclude_area"); excluded && excluded->values.size() >= 4) {
        const Vec2d excluded_size = excluded->values[2] - excluded->values[0];
        if (excluded_size.x() > 0 && bounds.size().x() <= width - excluded_size.x()) center.x() += excluded_size.x() / 2.;
        if (excluded_size.y() > 0 && bounds.size().y() <= depth - excluded_size.y()) center.y() += excluded_size.y() / 2.;
    }
    if (has_shared_area) center = shared_center;
    const Vec2d shift = center - bounds.center().head<2>();
    for (auto* object : model.objects) object->translate_instances(Vec3d(shift.x(), shift.y(), 0));
    if (xs && ys && !xs->empty() && !ys->empty()) {
        xs->values[index] += shift.x();
        ys->values[index] += shift.y();
    }
}
#endif
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             ConfigurationValidation* validation)
{
    using namespace Slic3r;
    Estimate estimate;
    Print print;
#ifndef PRUSA
    print.set_plate_origin(Vec3d::Zero());
    print.set_plate_index(model.curr_plate_index);
    for (const char* key : {"wipe_tower_x", "wipe_tower_y"}) {
        auto* positions = config.option<ConfigOptionFloats>(key);
        if (positions && !positions->values.empty() && positions->size() <= size_t(model.curr_plate_index))
            positions->values.resize(size_t(model.curr_plate_index) + 1, positions->values.front());
    }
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
    std::string gcode = output;
#ifndef PRUSA
    const bool archive = std::filesystem::path(output).extension() == ".3mf";
    if (archive) gcode += ".gcode";
    ScopeGuard cleanup([&] {
        std::error_code ec;
        if (archive) std::filesystem::remove(gcode, ec);
    });
#endif
    if (output.empty()) {
#ifdef PRUSA
        GCodeGenerator generator(&print);
#else
        GCode generator;
#endif
        generator.estimate(&print, result);
    } else print.export_gcode(gcode, &result);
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
    for (const auto& warning : result.warnings)
        estimate.warnings.push_back({warning.level, warning.msg, warning.error_code});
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
    if (archive) {
        PlateData plate;
        plate.plate_index = 0;
        plate.gcode_file = gcode;
        plate.is_sliced_valid = true;
        plate.gcode_prediction = std::to_string(int(estimate.estimated_print_time));
        plate.gcode_weight = std::to_string(estimate.material_g);
        plate.first_layer_time = std::to_string(result.initial_layer_time);
        plate.is_support_used = print.is_support_used();
        plate.toolpath_outside = result.toolpath_outside;
        plate.is_label_object_enabled = result.label_object_enabled;
        plate.timelapse_warning_code = result.timelapse_warning_code;
        plate.limit_filament_maps = result.limit_filament_maps;
        plate.layer_filaments = result.layer_filaments;
        plate.filament_change_sequence = result.filament_change_sequence;
        plate.nozzle_change_sequence = result.nozzle_change_sequence;
        plate.optimal_assignment = result.optimal_assignment;
        plate.parse_filament_info(&result);
        export_sliced_plate(model, config, plate, output);
    }
#endif
    return estimate;
}
}
