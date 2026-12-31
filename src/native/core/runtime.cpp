#include "print.hpp"
#include "geometry.hpp"
#include "configuration.hpp"
#include "libslic3r/Utils.hpp"
#include "libslic3r/BuildVolume.hpp"
#include "libslic3r/Preset.hpp"
#include "libslic3r/PlaceholderParser.hpp"
#include <boost/algorithm/string/predicate.hpp>
#ifdef PRUSA
#include "libslic3r/FileReader.hpp"
#include "libslic3r/GCode/GCodeProcessor.hpp"
#include "libslic3r/GCode/Thumbnails.hpp"
#include "libslic3r/Format/3mf.hpp"
#include "libslic3r/Format/SLAArchiveFormatRegistry.hpp"
#include "libslic3r/MultipleBeds.hpp"
#include "libslic3r/Thread.hpp"
#include "LocalesUtils.hpp"
#include <arrange-wrapper/ArrangeSettingsView.hpp>
#include <arrange-wrapper/ModelArrange.hpp>
#else
#include "libslic3r/LocalesUtils.hpp"
#include "libslic3r/ClipperUtils.hpp"
#include "libslic3r/GCode/Thumbnails.hpp"
#include "libslic3r/Format/bbs_3mf.hpp"
#include "libslic3r/Format/3mf.hpp"
#include "libslic3r/ModelArrange.hpp"
#include "libslic3r/Orient.hpp"
#endif
#include <tbb/task_arena.h>
#ifndef PRUSA
#include <tbb/task_scheduler_observer.h>
#endif
#include <tbb/scalable_allocator.h>
#include <chrono>
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <cctype>
#include <optional>
#include <set>
#include <mutex>
#ifdef __GLIBC__
#include <malloc.h>
#endif

namespace slicer_engine {
using namespace Slic3r;
static std::mutex mutex;

#ifndef PRUSA
class OrcaLocalesSetter : public tbb::task_scheduler_observer {
public:
    OrcaLocalesSetter() { observe(true); }
    ~OrcaLocalesSetter() override { observe(false); }
    void on_scheduler_entry(bool worker) override {
        if (worker) {
            static thread_local CNumericLocalesSetter worker_locale;
            (void)worker_locale;
        }
    }
};
#endif

#ifdef PRUSA
GCodePreview render_gcode_layer(const std::string& file, const std::vector<unsigned int>& layers, int width, int height, const std::string& palette, const std::string& view, const std::vector<std::string>& roles, bool travel, bool overlay)
{
    if (width < 32 || width > 4096 || height < 32 || height > 4096)
        throw std::invalid_argument("Invalid preview dimensions");
    std::lock_guard<std::mutex> guard(mutex);
    // shortcut: the upstream processor retains all moves; use streaming if large files require bounded memory.
    GCodeProcessor processor;
    processor.process_file(file);
    const auto& moves = processor.get_result().moves;
    constexpr float layer_height_tolerance_mm = 0.0001f;
    std::optional<float> first_height;
    bool multiple_heights = false, numbered_layers = false;
    for (const auto& move : moves) {
        numbered_layers |= move.layer_id > 0;
        if (move.type != EMoveType::Extrude) continue;
        if (!first_height) first_height = move.position.z();
        else if (std::abs(move.position.z() - *first_height) > layer_height_tolerance_mm) multiple_heights = true;
    }
    if (multiple_heights && !numbered_layers)
        throw std::invalid_argument("G-code has multiple heights but no recognized layer markers");
    Vec2d low = Vec2d::Constant(std::numeric_limits<double>::infinity());
    Vec2d high = Vec2d::Constant(-std::numeric_limits<double>::infinity());
    using Role = GCodeExtrusionRole;
    GCodePreview preview;
    const auto project = [&](const Vec3f& p) -> Vec2d {
        if (!p.allFinite()) throw std::invalid_argument("Invalid G-code coordinates");
        if (view == "section") return {p.x(), p.z()};
        if (view == "isometric")
            return {0.8660254 * (p.x() - p.y()), 0.5 * (p.x() + p.y()) + p.z()};
        return {p.x(), p.y()};
    };
    if (layers.size() > 32 || layers.size() * width * height > 16777216)
        throw std::invalid_argument("Preview exceeds 32 layers or 16 megapixels");
    std::map<unsigned int, std::vector<size_t>> selected;
    std::set<unsigned int> visible_layers;
    for (size_t i = 1; i < moves.size(); ++i) {
        const auto& move = moves[i];
        if (move.type != EMoveType::Travel && move.type != EMoveType::Extrude) continue;
        if (layers.empty()) {
            if (move.type == EMoveType::Extrude) {
                const double length = (moves[i - 1].position - move.position).norm();
                if (!std::isfinite(length)) throw std::invalid_argument("Invalid extrusion length");
                preview.lengths[move.layer_id][gcode_extrusion_role_to_string(move.extrusion_role)] += length;
            }
            continue;
        }
        if (std::find(layers.begin(), layers.end(), move.layer_id) == layers.end()) continue;
        const auto role = move.extrusion_role;
        const std::string group = role == Role::SupportMaterial ? "support" :
            role == Role::SupportMaterialInterface ? "interface" :
            role == Role::BridgeInfill ? "bridge" :
            role == Role::None || role == Role::Custom ? "unknown" :
            role == Role::Skirt || role == Role::WipeTower ? "auxiliary" : "model";
        if (move.type == EMoveType::Travel ? !travel :
            !roles.empty() && std::find(roles.begin(), roles.end(), group) == roles.end()) continue;
        for (const auto& position : {moves[i - 1].position, move.position}) {
            const Vec2d point = project(position);
            low = low.cwiseMin(point);
            high = high.cwiseMax(point);
        }
        visible_layers.insert(move.layer_id);
        selected[overlay ? layers.front() : move.layer_id].push_back(i);
    }
    if (layers.empty()) return preview;
    if (visible_layers.size() != layers.size())
        throw std::invalid_argument("The requested layer has no printable or travel moves after filtering");
    const Vec2d extent = high - low, center = (low + high) / 2;
    const double scale = std::min(width * 0.9 / std::max(extent.x(), 0.001), height * 0.9 / std::max(extent.y(), 0.001));
    ThumbnailData thumbnail;
    thumbnail.set(width, height);

    using RGB = std::array<unsigned char, 3>;
    static const std::map<Role, RGB> colors_by_role{
        {Role::Perimeter, {54, 118, 211}}, {Role::ExternalPerimeter, {16, 54, 126}},
        {Role::OverhangPerimeter, {185, 73, 42}}, {Role::InternalInfill, {220, 147, 12}},
        {Role::SolidInfill, {198, 93, 10}}, {Role::TopSolidInfill, {151, 42, 24}},
        {Role::Ironing, {96, 71, 158}}, {Role::BridgeInfill, {128, 42, 169}},
        {Role::GapFill, {112, 80, 48}}, {Role::Skirt, {44, 131, 147}},
        {Role::SupportMaterial, {0, 139, 80}}, {Role::SupportMaterialInterface, {213, 20, 118}},
        {Role::WipeTower, {121, 127, 24}}, {Role::Custom, {96, 96, 96}}, {Role::None, {32, 32, 32}}
    };
    for (const auto layer : layers) {
        std::fill(thumbnail.pixels.begin(), thumbnail.pixels.end(), 255);
        for (const auto type : {EMoveType::Travel, EMoveType::Extrude}) {
            for (const auto i : selected.at(layer)) {
                const auto& move = moves[i];
                if (move.type != type) continue;
                const auto pixel_position = [&](const Vec3f& p) -> Vec2d {
                    const Vec2d delta = (project(p) - center) * scale;
                    return {width / 2.0 + delta.x(), height / 2.0 - delta.y()};
                };
                const Vec2d a = pixel_position(moves[i - 1].position), b = pixel_position(move.position);
                std::string label;
                RGB color;
                if (type == EMoveType::Travel) {
                    label = "Travel";
                    color = {190, 190, 190};
                } else if (palette == "speed" || palette == "flow") {
                    const bool speed = palette == "speed";
                    const float value = speed ? move.feedrate : move.volumetric_rate();
                    if (!std::isfinite(value) || value < 0) throw std::invalid_argument("Invalid extrusion rate");
                    const int step = speed ? 50 : 5;
                    const int band = int(std::min(4.0f, value / step));
                    label = std::to_string(band * step) + (band == 4 ? "+" : "–" + std::to_string((band + 1) * step)) +
                        (speed ? " mm/s" : " mm³/s");
                    static constexpr RGB ramp[] = {{35,74,175},{0,152,183},{12,160,91},{232,154,29},{197,40,44}};
                    color = ramp[band];
                } else if (palette == "feature") {
                    label = gcode_extrusion_role_to_string(move.extrusion_role);
                    color = colors_by_role.at(move.extrusion_role);
                } else {
                    label = "T" + std::to_string(move.extruder_id);
                    const double hue = std::fmod(move.extruder_id * 0.618033988749895, 1.0) * 6;
                    const double fraction = hue - std::floor(hue), low_color = 0.2, down = 1 - 0.8 * fraction, up = low_color + 0.8 * fraction;
                    const std::array<std::array<double, 3>, 6> colors{{{{1, up, low_color}}, {{down, 1, low_color}},
                        {{low_color, 1, up}}, {{low_color, down, 1}}, {{up, low_color, 1}}, {{1, low_color, down}}}};
                    for (size_t channel = 0; channel < 3; ++channel)
                        color[channel] = static_cast<unsigned char>(colors[size_t(hue)][channel] * 204);
                }
                preview.legend.emplace(label, color);
                const int steps = std::max(1, int(std::ceil((b - a).cwiseAbs().maxCoeff())));
                for (int step = 0; step <= steps; ++step) {
                    const Vec2d point = a + (b - a) * (double(step) / steps);
                    const int x = int(std::round(point.x())), y = int(std::round(point.y()));
                    if (x < 0 || x >= width || y < 0 || y >= height) continue;
                    const size_t pixel = (size_t(y) * size_t(width) + size_t(x)) * 4;
                    for (size_t channel = 0; channel < 3; ++channel)
                        thumbnail.pixels[pixel + channel] = color[channel];
                }
            }
        }
        const auto png = GCodeThumbnails::compress_thumbnail(thumbnail, GCodeThumbnailsFormat::PNG);
        if (!png || !png->data || !png->size) throw std::runtime_error("Failed to encode G-code preview");
        preview.images.emplace_back(static_cast<const char*>(png->data), png->size);
        if (overlay) break;
    }
    return preview;
}
#endif


#ifndef PRUSA
static arrangement::ArrangePolygons bed_exclusions(const DynamicPrintConfig& config)
{
    arrangement::ArrangePolygons exclusions;
    if (const auto* points = config.option<ConfigOptionPoints>("bed_exclude_area"))
        for (size_t i = 0; i + 3 < points->values.size(); i += 4) {
            BoundingBoxf area;
            for (size_t j = 0; j < 4; ++j) area.merge(points->values[i + j]);
            arrangement::ArrangePolygon region;
            region.poly.contour = Polygon({
                {scaled(area.min.x()), scaled(area.min.y())},
                {scaled(area.max.x()), scaled(area.min.y())},
                {scaled(area.max.x()), scaled(area.max.y())},
                {scaled(area.min.x()), scaled(area.max.y())},
            });
            region.bed_idx = 0;
            region.is_virt_object = true;
            region.height = 1;
            exclusions.emplace_back(std::move(region));
        }
    return exclusions;
}
#endif

static Model load(const std::vector<std::string>& files, int plate_id = 0,
                  DynamicPrintConfig* project_config = nullptr
#ifdef PRUSA
                  , boost::optional<Semver>* project_version = nullptr
#else
                  , size_t* plate_count = nullptr
#endif
                  )
{
    if (files.empty()) throw std::invalid_argument("At least one model is required");
#ifndef PRUSA
    set_temporary_dir(std::filesystem::temp_directory_path().string());
#endif
    Model model;
    bool has_project_config = false;
    for (const auto& file : files) {
        if (!std::filesystem::is_regular_file(file)) throw std::invalid_argument("Model does not exist: " + file);
        DynamicPrintConfig imported_config;
        ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Enable);
        const bool import_config = project_config && boost::algorithm::iends_with(file, ".3mf");
#ifdef PRUSA
        boost::optional<Semver> version;
        Model part = import_config
            ? FileReader::load_model_with_config(file, &imported_config, &substitutions,
                version, FileReader::LoadAttribute::AddDefaultInstances)
            : FileReader::load_model(file);
        if (project_version && import_config) *project_version = version;
#else
        constexpr double step_linear_deflection_mm = 0.003;
        constexpr double step_angular_deflection_rad = 0.5;
        std::vector<Preset*> project_presets;
        ScopeGuard cleanup_presets([&] { for (auto* preset : project_presets) delete preset; });
        PlateDataPtrs project_plates;
        ScopeGuard cleanup_plates([&] { release_PlateData_list(project_plates); });
        const auto strategy = LoadStrategy::AddDefaultInstances | LoadStrategy::LoadModel;
        Model part = boost::algorithm::iends_with(file, ".step") || boost::algorithm::iends_with(file, ".stp")
            ? Model::read_from_step(file, strategy, nullptr, nullptr, nullptr,
                step_linear_deflection_mm, step_angular_deflection_rad, false)
            : Model::read_from_file(file, import_config ? &imported_config : nullptr,
                import_config ? &substitutions : nullptr,
                import_config ? strategy | LoadStrategy::LoadConfig : strategy, plate_count ? &project_plates : nullptr, &project_presets,
                nullptr, nullptr, nullptr, nullptr, nullptr, plate_id);
        if (plate_count) *plate_count = project_plates.size();
#endif
        if (import_config && !imported_config.keys().empty()) {
            if (has_project_config && (!project_config->diff(imported_config).empty() ||
                                       !imported_config.diff(*project_config).empty()))
                throw std::invalid_argument("Conflicting 3MF project configurations are not supported");
            project_config->apply(imported_config, true);
            has_project_config = true;
        }
        for (const auto* object : part.objects) model.add_object(*object);
    }
    if (model.objects.empty()) throw std::invalid_argument("Empty model");
    return model;
}

static Transform3d project_transform(const configuration::json& values)
{
    if (!values.is_array() || values.size() != 12)
        throw std::invalid_argument("A 3MF transform must have 12 values");
    Transform3d transform = Transform3d::Identity();
    for (size_t row = 0; row < 3; ++row) {
        for (size_t column = 0; column < 3; ++column)
            transform(row, column) = values[column * 3 + row].get<double>();
        transform(row, 3) = values[9 + row].get<double>();
    }
    if (!transform.matrix().allFinite()) throw std::invalid_argument("Invalid 3MF transform");
    return transform;
}

static void add_project_part(ModelObject& object, const configuration::json& part)
{
    const std::string file = part.at("file_path").get<std::string>();
    Model source = load({file});
    source.add_default_instances();
    const Transform3d transform = project_transform(part.at("transform").at("values"));
    for (const auto* source_object : source.objects)
        for (const auto* source_instance : source_object->instances)
            for (const auto* source_volume : source_object->volumes) {
                auto* volume = object.add_volume(*source_volume);
                const Transform3d placement = transform * source_instance->get_matrix() * source_volume->get_matrix();
                volume->set_transformation(placement);
                if (!volume->get_matrix().matrix().isApprox(placement.matrix(), 1e-8))
                    throw std::invalid_argument("Part transform cannot be represented by the slicer");
                if (!part.at("name").is_null()) volume->name = part.at("name").get<std::string>();
                if (!part.at("material_slot").is_null())
                    volume->config.set("extruder", part.at("material_slot").get<int>());
            }
}

static DynamicPrintConfig project_config(const configuration::json& project)
{
    using configuration::json;
    json options = json::object();
    const auto& printer = project.at("printer");
    if (!printer.is_null()) {
        for (const auto& [source, target] : {
                 std::pair{"model", "printer_model"},
                 std::pair{"profile", "printer_settings_id"},
                 std::pair{"nozzle_diameters_mm", "nozzle_diameter"}}) {
            const auto& value = printer.at(source);
            if (!value.is_null() && (!value.is_array() || !value.empty())) options[target] = value;
        }
        if (!printer.at("bed_shape_mm").is_null())
#ifdef PRUSA
            options["bed_shape"] = printer.at("bed_shape_mm");
#else
            options["printable_area"] = printer.at("bed_shape_mm");
#endif
    }
    auto slots = project.at("material_slots").get<std::vector<json>>();
    std::sort(slots.begin(), slots.end(), [](const auto& left, const auto& right) {
        return left.at("slot").template get<int>() < right.at("slot").template get<int>();
    });
    for (size_t index = 0; index < slots.size(); ++index)
        if (slots[index].at("slot").get<size_t>() != index + 1)
            throw std::invalid_argument("Material slots must be consecutive from 1");
    for (const auto& [source, target] : {
             std::pair{"color", "filament_colour"}, std::pair{"material", "filament_type"},
             std::pair{"profile", "filament_settings_id"}, std::pair{"density_g_cm3", "filament_density"},
             std::pair{"diameter_mm", "filament_diameter"}, std::pair{"manufacturer", "filament_vendor"},
             std::pair{"filament_id", "filament_ids"}}) {
        json values = json::array();
        bool any = false, missing = false;
        for (const auto& slot : slots) {
            const auto& value = slot.at(source);
            any |= !value.is_null();
            missing |= value.is_null();
            values.push_back(value);
        }
        if (!any) continue;
        if (missing) throw std::invalid_argument(std::string("Incomplete material setting: ") + source);
#ifdef PRUSA
        if (std::string(source) == "color" &&
            std::any_of(values.begin(), values.end(), [](const auto& value) {
                return value.template get<std::string>().size() != 7;
            }))
            throw std::invalid_argument("Prusa filament colors must be RGB");
        if (std::string(source) == "filament_id")
            throw std::invalid_argument("Prusa does not support filament IDs");
        if (std::string(source) == "manufacturer") {
            if (!std::all_of(values.begin(), values.end(), [&](const auto& value) { return value == values[0]; }))
                throw std::invalid_argument("Prusa requires a shared filament manufacturer");
            options[target] = values[0];
            continue;
        }
#endif
        options[target] = std::move(values);
    }
    DynamicPrintConfig config;
    configuration::apply_json(config, options.dump());
#ifndef PRUSA
    if (!config.has("filament_colour")) {
        // Orca's 3MF writer requires this option when writing plate metadata.
        auto* colors = config.option<ConfigOptionStrings>("filament_colour", true);
        const auto color = colors->values.at(0);
        colors->values.resize(std::max<size_t>(1, slots.size()), color);
    }
#endif
    return config;
}

static DynamicPrintConfig load_configuration(const std::string& technology,
                                             const std::vector<std::string>& profiles,
                                             const std::string& options_json, size_t filament_count = 0,
                                             const DynamicPrintConfig* project_config = nullptr,
                                             const std::vector<size_t>& priority_profiles = {},
                                             const std::vector<std::string>& filament_option_keys = {})
{
    if (filament_count > profiles.size()) throw std::invalid_argument("Invalid filament profile count");
    DynamicPrintConfig config;
#ifdef PRUSA
    if (technology == "sla") config.apply(SLAFullPrintConfig(), true);
    else
#endif
        config.apply(FullPrintConfig(), true);
    auto apply_profiles = [&](const std::vector<std::string>& paths, size_t filaments) {
#ifndef PRUSA
        std::vector<DynamicPrintConfig> filament_configs;
#endif
        size_t index = 0;
        for (const auto& profile : paths) {
            if (!std::filesystem::is_regular_file(profile)) throw std::invalid_argument("Profile does not exist: " + profile);
#ifdef PRUSA
            config.load(profile, ForwardCompatibilitySubstitutionRule::Disable);
#else
            ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Disable);
            std::map<std::string, std::string> values;
            std::string reason;
            DynamicPrintConfig filament;
            DynamicPrintConfig& destination = filaments > 1 && index >= paths.size() - filaments ? filament : config;
            if (destination.load_from_json(profile, substitutions, true, values, reason) != 0)
                throw std::invalid_argument("Invalid profile: " + reason);
            if (&destination == &filament) filament_configs.emplace_back(std::move(filament));
#endif
            ++index;
        }
#ifndef PRUSA
        if (filaments > 1) {
            for (const auto& key : Preset::filament_options()) {
                if (key == "compatible_prints" || key == "compatible_printers") continue;
                auto* destination = config.option(key, false);
                if (!destination) continue;
                if (destination->is_scalar()) {
                    if (const auto* source = filament_configs.front().option(key)) destination->set(source);
                } else {
                    auto* values = static_cast<ConfigOptionVectorBase*>(destination);
                    const auto* definition = print_config_def.get(key);
                    const auto* fallback = definition ? definition->default_value.get() : nullptr;
                    const auto* fallback_vector = dynamic_cast<const ConfigOptionVectorBase*>(fallback);
                    if (fallback_vector && fallback_vector->empty()) fallback = nullptr;
                    values->resize(filaments, fallback);
                    for (size_t i = 0; i < filaments; ++i)
                        if (const auto* source = filament_configs[i].option(key)) values->set_at(source, i, 0);
                }
            }
        }
#endif
    };
    apply_profiles(profiles, filament_count);
    if (project_config && !project_config->keys().empty()) {
        config.apply(*project_config, true);
        std::vector<std::string> selected_profiles;
        size_t selected_filaments = 0;
        for (const auto index : priority_profiles) {
            if (index >= profiles.size()) throw std::invalid_argument("Invalid profile index");
            selected_profiles.push_back(profiles[index]);
            if (index >= profiles.size() - filament_count) ++selected_filaments;
        }
        apply_profiles(selected_profiles, selected_filaments);
    }
#ifndef PRUSA
    const auto* original_diameters = config.option<ConfigOptionFloats>("filament_diameter");
    const auto material_count = original_diameters ? original_diameters->size() : 0;
#endif
    configuration::apply_json(config, options_json);
#ifndef PRUSA
    for (const auto& key : filament_option_keys) {
        auto* values = dynamic_cast<ConfigOptionVectorBase*>(config.option(key, false));
        if (values && !values->empty() && material_count > 1) {
            values->resize(material_count);
            for (size_t i = 1; i < material_count; ++i) values->set_at(values, i, 0);
        }
    }
    auto* colours = config.option<ConfigOptionStrings>("filament_colour");
    const auto* diameters = config.option<ConfigOptionFloats>("filament_diameter");
    if (colours && diameters && colours->size() < diameters->size()) {
        if (colours->empty()) throw std::invalid_argument("At least one filament colour is required");
        colours->resize(diameters->size());
    }
#endif
    return config;
}

static void check_profile_printer(const Preset& profile, const PresetWithVendorProfile& printer,
                                  const DynamicPrintConfig& extra, ProfileCompatibility& result)
{
    const auto* names = profile.config.option<ConfigOptionStrings>("compatible_printers");
    const auto& condition = profile.compatible_printers_condition();
    if ((!names || names->values.empty()) && !condition.empty()) {
        try { PlaceholderParser::evaluate_boolean_expression(condition, printer.preset.config, &extra); }
        catch (const std::runtime_error&) { result.checked = false; return; }
    }
    if (!is_compatible_with_printer(PresetWithVendorProfile(profile, nullptr), printer, &extra))
        result.errors.emplace_back(profile.name + " is incompatible with the selected printer");
}

static void check_profile_process(const Preset& profile, const PresetWithVendorProfile& process,
                                  const PresetWithVendorProfile& printer, ProfileCompatibility& result)
{
    const auto* names = profile.config.option<ConfigOptionStrings>("compatible_prints");
    const auto& condition = profile.compatible_prints_condition();
    if ((!names || names->values.empty()) && !condition.empty()) {
        try { PlaceholderParser::evaluate_boolean_expression(condition, process.preset.config); }
        catch (const std::runtime_error&) { result.checked = false; return; }
    }
    if (!is_compatible_with_print(PresetWithVendorProfile(profile, nullptr), process, printer))
        result.errors.emplace_back(profile.name + " is incompatible with the selected print profile");
}

#ifdef PRUSA
class ProfilePreset : public Preset {
public:
    ProfilePreset(Type type, const std::string& path)
        : Preset(type, std::filesystem::path(path).stem().string())
    {
        if (!path.empty()) config.load(path, ForwardCompatibilitySubstitutionRule::Disable);
    }
};

ProfileCompatibility check_profile_compatibility(const std::string& options_json,
    const std::string& printer_path, const std::string& print_path, const std::string& material_path,
    const std::string& technology)
{
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
    std::lock_guard<std::mutex> guard(mutex);
    std::vector<std::string> paths;
    for (const auto& path : {printer_path, print_path, material_path}) if (!path.empty()) paths.push_back(path);
    auto config = load_configuration(technology, paths, options_json);
    ProfilePreset printer(Preset::TYPE_PRINTER, printer_path);
    ProfilePreset print(technology == "sla" ? Preset::TYPE_SLA_PRINT : Preset::TYPE_PRINT, print_path);
    ProfilePreset material(technology == "sla" ? Preset::TYPE_SLA_MATERIAL : Preset::TYPE_FILAMENT, material_path);
    ProfilePreset active_print(technology == "sla" ? Preset::TYPE_SLA_PRINT : Preset::TYPE_PRINT, print_path);
    printer.config = config;
    active_print.config = config;
    PresetWithVendorProfile active_printer(printer, nullptr), active_process(active_print, nullptr);
    DynamicPrintConfig extra;
    extra.set_key_value("printer_preset", new ConfigOptionString(printer.name));
    if (const auto* nozzles = printer.config.option<ConfigOptionFloats>("nozzle_diameter"))
        extra.set_key_value("num_extruders", new ConfigOptionInt(static_cast<int>(nozzles->values.size())));
    ProfileCompatibility result;
    if (printer_path.empty() || print_path.empty()) result.checked = false;
    else check_profile_printer(print, active_printer, extra, result);
    if (printer_path.empty() || material_path.empty()) result.checked = false;
    else check_profile_printer(material, active_printer, extra, result);
    if (printer_path.empty() || print_path.empty() || material_path.empty()) result.checked = false;
    else check_profile_process(material, active_process, active_printer, result);
    return result;
}
#else
class ProfilePreset : public Preset {
public:
    ProfilePreset(Type type, const std::string& name, const std::string& path) : Preset(type, name)
    {
        ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Disable);
        std::map<std::string, std::string> values;
        std::string reason;
        if (config.load_from_json(path, substitutions, true, values, reason) != 0)
            throw std::invalid_argument("Invalid profile: " + reason);
    }
};

ProfileCompatibility check_profile_compatibility(const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& printer_name,
    const std::string& print_name, const std::vector<std::string>& filament_names)
{
    if (profiles.size() != filament_names.size() + 2 || filament_names.empty())
        throw std::invalid_argument("Incomplete Orca profiles");
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration("fdm", profiles, options_json, filament_names.size());
    config.normalize_fdm();
    ProfilePreset printer(Preset::TYPE_PRINTER, printer_name, profiles[0]);
    ProfilePreset print(Preset::TYPE_PRINT, print_name, profiles[1]);
    ProfilePreset active_print(Preset::TYPE_PRINT, print_name, profiles[1]);
    printer.is_system = true;
    printer.config = config;
    active_print.config = config;
    PresetWithVendorProfile active_printer(printer, nullptr), active_process(active_print, nullptr);
    DynamicPrintConfig extra;
    extra.set_key_value("printer_preset", new ConfigOptionString(printer.name));
    if (const auto* nozzles = printer.config.option<ConfigOptionFloats>("nozzle_diameter"))
        extra.set_key_value("num_extruders", new ConfigOptionInt(static_cast<int>(nozzles->values.size())));
    ProfileCompatibility result;
    check_profile_printer(print, active_printer, extra, result);
    for (size_t i = 0; i < filament_names.size(); ++i) {
        ProfilePreset filament(Preset::TYPE_FILAMENT, filament_names[i], profiles[i + 2]);
        check_profile_printer(filament, active_printer, extra, result);
        check_profile_process(filament, active_process, active_printer, result);
    }
    return result;
}
#endif

static Result run_impl(const std::vector<std::string>& files, const std::string& options_json,
           const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
           const std::string& output_path, const std::string& resources, int threads, bool release_memory,
           ConfigurationValidation* validation
#ifndef PRUSA
           , size_t filament_count, const std::vector<MaterialAssignment>& assignments, int plate_id,
           const std::vector<std::vector<size_t>>& plate_instances
#else
           , int plate_id
#endif
           , const std::vector<size_t>& priority_profiles
#ifndef PRUSA
           , const std::vector<std::string>& filament_option_keys
#endif
           )
{
    if (threads < 1) throw std::invalid_argument("threads must be positive");
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
#ifdef PRUSA
    std::string extension = files.size() == 1 ? std::filesystem::path(files.front()).extension().string() : "";
    std::transform(extension.begin(), extension.end(), extension.begin(), [](unsigned char ch) { return std::tolower(ch); });
    if (plate_id < 0 || (plate_id && (files.size() != 1 || extension != ".3mf")))
        throw std::invalid_argument("Plate selection requires one 3MF project");
#endif
#ifndef PRUSA
    if (technology == "sla") throw std::invalid_argument("Orca does not support SLA");
    if (plate_id < 0 || (plate_id && (files.size() != 1 || !boost::algorithm::iends_with(files.front(), ".3mf"))))
        throw std::invalid_argument("Plate selection requires one 3MF project");
#endif
    std::lock_guard<std::mutex> guard(mutex);
    const auto started = std::chrono::steady_clock::now();
    Result result;
    {
        tbb::task_arena arena(threads);
        arena.execute([&] {
            CNumericLocalesSetter numeric_locale;
#ifdef PRUSA
            TBBLocalesSetter locales_setter;
#else
            OrcaLocalesSetter locales_setter;
#endif
            set_logging_level(0);
            if (!resources.empty()) set_resources_dir(resources);
            DynamicPrintConfig project_config;
#ifdef PRUSA
            boost::optional<Semver> project_version;
            Model model = load(files, plate_id, &project_config, &project_version);
#else
            size_t plate_count = 0;
            Model model = load(files, plate_id, &project_config, plate_id ? &plate_count : nullptr);
            if (plate_id) model.curr_plate_index = plate_id - 1;
#endif
            DynamicPrintConfig config = load_configuration(technology, profiles, options_json
#ifndef PRUSA
                , filament_count
#else
                , 0
#endif
                , &project_config, priority_profiles
#ifndef PRUSA
                , filament_option_keys
#endif
            );
            result.output_path = output_path;
#ifdef PRUSA
            if (technology == "sla" && !output_path.empty()) {
                const std::string extension = std::filesystem::path(output_path).extension().string();
                if (extension.empty()) {
                    const char* suffix = get_default_extension(config.opt_string("sla_archive_format").c_str());
                    if (!suffix) throw std::invalid_argument("Unsupported SLA archive format");
                    result.output_path += std::string(".") + suffix;
                } else {
                    bool found = false;
                    for (const auto& entry : registered_sla_archives())
                        for (const auto& suffix : get_extensions(entry))
                            if (extension == std::string(".") + suffix) {
                                config.set_deserialize_strict("sla_archive_format", entry.id);
                                found = true;
                            }
                    if (!found) throw std::invalid_argument("Unsupported SLA output extension: " + extension);
                }
            }
#endif
            if (technology == "fdm") config.normalize_fdm();
            if (validation || !project_config.keys().empty()) {
                std::string config_error;
#ifdef PRUSA
                config_error = technology == "sla" ? validate_sla_configuration(config) : config.validate();
#else
                for (const auto& [setting, message] : config.validate()) {
                    if (!config_error.empty()) config_error += "; ";
                    config_error += setting + ": " + message;
                }
#endif
                if (!config_error.empty()) {
                    if (!validation) throw std::invalid_argument(config_error);
                    validation->error = std::move(config_error);
                    return;
                }
            }
#ifdef PRUSA
            if (plate_id) {
                if (plate_id > MultipleBeds::get_max_beds()) throw std::invalid_argument("Plate number exceeds PrusaSlicer limit");
                const auto* shape = config.option<ConfigOptionPoints>("bed_shape");
                if (!shape || shape->values.empty()) throw std::invalid_argument("Plate selection requires a configured bed shape");
                const auto previous_beds = s_multiple_beds;
                ScopeGuard restore_beds([&] { s_multiple_beds = previous_beds; });
                s_multiple_beds.update_build_volume(BoundingBoxf(shape->values));
                BuildVolume volume(shape->values, config.opt_float("max_print_height"));
                if (project_version && *project_version < Semver("2.9.0-alpha1"))
                    s_multiple_beds.rearrange_after_load(model, volume);
                s_multiple_beds.update_shown_beds(model, volume);
                const int bed_index = plate_id - 1;
                if (bed_index >= s_multiple_beds.get_number_of_beds() || !s_multiple_beds.is_bed_occupied(bed_index))
                    throw std::invalid_argument("Requested plate is empty or missing");
                Model selected;
                auto copy_selected = [&] { selected = model; };
                if (technology == "sla") MultipleBedsUtils::with_single_bed_model_sla(model, bed_index, copy_selected);
                else MultipleBedsUtils::with_single_bed_model_fff(model, bed_index, copy_selected);
                if (technology == "sla") {
                    for (size_t i = selected.objects.size(); i-- > 0;) {
                        auto* object = selected.objects[i];
                        for (size_t j = object->instances.size(); j-- > 0;)
                            if (!object->instances[j]->printable) object->delete_instance(j);
                        if (object->instances.empty()) selected.delete_object(i);
                    }
                }
                model = std::move(selected);
            }
#endif
#ifndef PRUSA
            if (plate_id) {
                if (model.objects.size() != plate_instances.size())
                    throw std::invalid_argument("Plate objects do not match the imported model");
                for (size_t i = 0; i < model.objects.size(); ++i) {
                    auto* object = model.objects[i];
                    const auto& selected = plate_instances[i];
                    if (selected.empty() || *std::max_element(selected.begin(), selected.end()) >= object->instances.size())
                        throw std::invalid_argument("Plate instances do not match the imported model");
                    for (size_t j = object->instances.size(); j-- > 0;)
                        if (std::find(selected.begin(), selected.end(), j) == selected.end()) object->delete_instance(j);
                }
            }
            std::set<std::pair<size_t, std::optional<size_t>>> assigned;
            for (const auto& assignment : assignments) {
                if (!assignment.filament_slot || assignment.filament_slot > filament_count ||
                    assignment.object_index >= model.objects.size() ||
                    (assignment.part_index && *assignment.part_index >= model.objects[assignment.object_index]->volumes.size()) ||
                    !assigned.emplace(assignment.object_index, assignment.part_index).second) {
                    if (validation) {
                        validation->error = "Invalid or duplicate material assignment";
                        return;
                    }
                    throw std::invalid_argument("Invalid or duplicate material assignment");
                }
            }
            for (const auto& assignment : assignments) if (!assignment.part_index) {
                auto* object = model.objects[assignment.object_index];
                object->config.set("extruder", int(assignment.filament_slot));
                for (auto* volume : object->volumes) volume->config.set("extruder", int(assignment.filament_slot));
            }
            for (const auto& assignment : assignments) if (assignment.part_index)
                model.objects[assignment.object_index]->volumes[*assignment.part_index]->config.set("extruder", int(assignment.filament_slot));
#endif
            model.add_default_instances();
            const auto transforms = configuration::json::parse(transforms_json);
#ifndef PRUSA
            if (const auto orient = transforms.find("orient"); orient != transforms.end()) {
                const std::string value = configuration::scalar_text(*orient);
                if (value != "0" && value != "1") throw std::invalid_argument("Invalid orientation setting");
                if (value == "1") for (auto* object : model.objects) orientation::orient(object);
            }
#endif
            bool arrange = false;
            bool dont_arrange = false;
            bool ensure_on_bed = true;
            bool allow_rotations = false;
            for (const auto& [key, item] : transforms.items()) {
                const std::string value = configuration::scalar_text(item);
                if (key == "orient") {
#ifdef PRUSA
                    throw std::invalid_argument("Prusa auto-orientation is unavailable");
#endif
                } else if (key == "scale") {
                    const double factor = std::stod(value);
                    if (!std::isfinite(factor) || factor <= 0) throw std::invalid_argument("Invalid scale");
                    for (auto* object : model.objects) object->scale(factor);
                } else if (key == "rotate" || key == "rotate_x" || key == "rotate_y") {
                    const double radians = std::stod(value) * 3.14159265358979323846 / 180.;
                    if (!std::isfinite(radians)) throw std::invalid_argument("Invalid rotation");
                    for (auto* object : model.objects) object->rotate(radians, key == "rotate_x" ? X : key == "rotate_y" ? Y : Z);
                } else if (key == "ensure_on_bed") ensure_on_bed = value != "0";
                else if (key == "allow_rotations") allow_rotations = value != "0";
                else if (key == "arrange" || key == "merge") arrange = value != "0";
                else if (key == "dont_arrange") dont_arrange = value != "0";
                else throw std::invalid_argument("Unsupported native transform: " + key);
            }
            const auto* bed = config.option<ConfigOptionPoints>(
#ifdef PRUSA
                "bed_shape"
#else
                "printable_area"
#endif
            );
            BoundingBoxf box;
            if (bed) for (const auto& point : bed->values) box.merge(point);
#ifndef PRUSA
            if (plate_id) {
                const auto* original_bed = project_config.option<ConfigOptionPoints>("printable_area");
                BoundingBoxf original_box;
                if (original_bed) for (const auto& point : original_bed->values) original_box.merge(point);
                if (!original_box.defined) {
                    const auto* definition = print_config_def.get("printable_area");
                    const auto* default_bed = definition ? dynamic_cast<const ConfigOptionPoints*>(definition->default_value.get()) : nullptr;
                    if (default_bed) for (const auto& point : default_bed->values) original_box.merge(point);
                }
                if (!box.defined || !original_box.defined || !plate_count)
                    throw std::invalid_argument("Plate geometry is unavailable");
                const auto columns = static_cast<size_t>(std::ceil(std::sqrt(static_cast<double>(plate_count))));
                const auto index = static_cast<size_t>(plate_id - 1);
                const int old_width = original_box.size().x(), old_depth = original_box.size().y();
                const int new_width = box.size().x(), new_depth = box.size().y();
                const auto* old_height = project_config.option<ConfigOptionFloat>("printable_height");
                const auto* old_exclusions = project_config.option<ConfigOptionPoints>("bed_exclude_area");
                const auto* new_exclusions = config.option<ConfigOptionPoints>("bed_exclude_area");
                const Pointfs no_exclusions;
                const bool exclusions_changed = (old_exclusions ? old_exclusions->values : no_exclusions) !=
                    (new_exclusions ? new_exclusions->values : no_exclusions);
                const bool reduced = old_width > new_width || old_depth > new_depth ||
                    (old_height && int(old_height->value) > int(config.opt_float("printable_height")));
                Vec2d center_shift = Vec2d::Zero();
                if (!reduced && (old_width < new_width || old_depth < new_depth)) {
                    center_shift = Vec2d((new_width - old_width) / 2., (new_depth - old_depth) / 2.);
                    for (const auto& [key, shift] : {std::pair{"wipe_tower_x", center_shift.x()},
                                                     std::pair{"wipe_tower_y", center_shift.y()}}) {
                        auto* positions = config.option<ConfigOptionFloats>(key);
                        if (positions && !positions->values.empty()) {
                            if (positions->size() <= index) positions->values.resize(index + 1, positions->values.front());
                            positions->values[index] += shift;
                        }
                    }
                }
                const Vec2d bed_shift = box.min - original_box.min;
                const Vec3d offset(-old_width * 1.2 * (index % columns) + center_shift.x() + bed_shift.x(),
                                   old_depth * 1.2 * (index / columns) + center_shift.y() + bed_shift.y(), 0);
                for (auto* object : model.objects) object->translate_instances(offset);
                if (reduced || (old_width == new_width && old_depth == new_depth && exclusions_changed))
                    recenter_plate(model, config, box);
            }
#endif
            if (ensure_on_bed)
                for (auto* object : model.objects) object->ensure_on_bed();
            if (arrange && !dont_arrange) {
#ifdef PRUSA
                if (!bed || bed->values.empty()) throw PlacementError("A build plate is required for arrangement");
                const auto previous_beds = s_multiple_beds;
                ScopeGuard restore_beds([&] { s_multiple_beds = previous_beds; });
                s_multiple_beds.update_build_volume(box);
                arr2::ArrangeSettings params;
                params.set_distance_from_objects(min_object_distance(config));
                const auto arrange_bed = arr2::to_arrange_bed(get_bed_shape(config), s_multiple_beds.get_bed_gap());
                if (!arrange_objects(model, arrange_bed, params)) throw PlacementError("Objects could not fit on the configured bed");
                BuildVolume volume(bed->values, config.opt_float("max_print_height"));
                s_multiple_beds.update_shown_beds(model, volume);
                const auto& assignments = s_multiple_beds.get_inst_map();
                for (const auto* object : model.objects)
                    for (const auto* instance : object->instances)
                        if (instance->printable && (assignments.find(instance->id()) == assignments.end()
                            || assignments.at(instance->id()) != 0 || instance->print_volume_state != ModelInstancePVS_Inside))
                            throw PlacementError("Object " + object->name + " could not fit within the configured build volume");
#else
                ArrangeParams params(scaled(min_object_distance(config)));
                params.allow_rotations = allow_rotations;
                params.progressind = [](unsigned, std::string) {};
                ModelInstancePtrs instances;
                auto polygons = get_arrange_polys(model, instances);
                // Orca treats -1 as unfit; candidates must start on physical bed 0.
                for (auto& polygon : polygons) polygon.bed_idx = 0;
                arrangement::update_selected_items_inflation(polygons, &config, params);
                const auto exclusions = bed_exclusions(config);
                if (!exclusions.empty()) params.do_final_align = false;
                arrangement::arrange(polygons, exclusions, get_bed_shape(config), params);
                const Polygon printable(get_bed_shape(config));
                for (size_t index = 0; index < polygons.size(); ++index) {
                    if (polygons[index].bed_idx != 0 || !diff_ex(polygons[index].transformed_poly(), printable).empty())
                        throw PlacementError("Object " + instances[index]->get_object()->name + " could not fit on the configured bed");
                    for (const auto& exclusion : exclusions)
                        if (!intersection_ex(polygons[index].transformed_poly(), exclusion.poly).empty())
                            throw PlacementError("Object " + instances[index]->get_object()->name + " overlaps an excluded area");
                }
                if (!apply_arrange_polys(polygons, instances, throw_if_out_of_bed)) {
                    throw PlacementError("Objects could not fit on the configured bed");
                }
#endif
            }
#ifdef PRUSA
            else if (!plate_id)
#else
            else if (!plate_id)
#endif
                model.center_instances_around_point(box.defined ? box.center() : Vec2d(0, 0));
#ifndef PRUSA
            if (arrange && !dont_arrange)
                for (const auto* object : model.objects)
                    for (const auto* instance : object->instances) {
                        if (!instance->printable) continue;
                        const auto bounds = object->instance_bounding_box(*instance);
                        if (bounds.defined && bounds.max.z() > config.opt_float("printable_height") + EPSILON)
                            throw PlacementError("Object " + object->name + " exceeds the configured build height");
                    }
#endif
            if (validation) {
                if (!bed || bed->values.empty()) throw std::invalid_argument("A build plate is required");
#ifdef PRUSA
                BuildVolume volume(bed->values, config.opt_float("max_print_height"));
#else
                BuildVolume volume(bed->values, config.opt_float("printable_height"), {}, {});
#endif
                if (!volume.valid()) throw std::invalid_argument("Invalid build plate shape");
                TriangleMesh mesh;
                for (const auto* object : model.objects) {
                    const auto raw = object->raw_mesh();
                    for (const auto* instance : object->instances) if (instance->printable) {
                        auto part = raw;
                        instance->transform_mesh(&part);
                        mesh.merge(part);
                    }
                }
                validation->fits = !mesh.empty() &&
                    volume.object_state(mesh.its, Transform3f::Identity(), false, false) == BuildVolume::ObjectState::Inside;
                validation->model_checked = true;
#ifndef PRUSA
                if (validation->fits) {
                    const auto exclusions = bed_exclusions(config);
                    if (!exclusions.empty()) {
                        const auto projection = mesh.horizontal_projection();
                        for (const auto& region : exclusions) {
                            for (const auto& polygon : projection)
                                if (!intersection_ex(polygon, region.poly).empty()) validation->fits = false;
                        }
                    }
                }
#endif
                if (!validation->fits) {
                    validation->error = "Model does not fit the configured build volume";
                    return;
                }
            }
            if (!output_path.empty() && !std::filesystem::is_directory(std::filesystem::path(output_path).parent_path()))
                throw std::invalid_argument("Output directory does not exist");
#ifdef PRUSA
            result.estimate = technology == "sla" ? sla(model, config, result.output_path, validation) : fdm(model, config, result.output_path, validation);
#else
            result.estimate = fdm(model, config, result.output_path, validation);
#endif
            if (validation) return;
            if (result.estimate.material_ml <= 0 || !std::isfinite(result.estimate.estimated_print_time))
                throw std::runtime_error("Invalid print statistics");
            if (result.estimate.material_g <= 0 || !std::isfinite(result.estimate.material_g))
                throw std::invalid_argument("Material density must be positive; provide a material profile or density setting");
            auto snapshot = configuration::json::object();
            for (const auto& key : config.keys())
                snapshot[key] = configuration::option_json(*config.def()->get(key), *config.option(key));
            result.settings_json = snapshot.dump();
        });
    }
    if (release_memory) {
        scalable_allocation_command(TBBMALLOC_CLEAN_ALL_BUFFERS, nullptr);
#ifdef __GLIBC__
        malloc_trim(0);
#endif
    }
    result.calculation_time = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
    return result;
}

Result run(const std::vector<std::string>& files, const std::string& options_json,
           const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
           const std::string& output_path, const std::string& resources, int threads, bool release_memory
#ifndef PRUSA
           , size_t filament_count, const std::vector<MaterialAssignment>& assignments, int plate_id,
           const std::vector<std::vector<size_t>>& plate_instances
#else
           , int plate_id
#endif
           , const std::vector<size_t>& priority_profiles
#ifndef PRUSA
           , const std::vector<std::string>& filament_option_keys
#endif
           )
{
    return run_impl(files, options_json, profiles, transforms_json, technology, output_path, resources, threads, release_memory, nullptr
#ifndef PRUSA
        , filament_count, assignments, plate_id, plate_instances
#else
        , plate_id
#endif
        , priority_profiles
#ifndef PRUSA
        , filament_option_keys
#endif
    );
}

ConfigurationValidation validate_configuration(const std::vector<std::string>& files, const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
    const std::string& resources, int threads, bool release_memory
#ifndef PRUSA
    , size_t filament_count, const std::vector<MaterialAssignment>& assignments, int plate_id,
    const std::vector<std::vector<size_t>>& plate_instances
#else
    , int plate_id
#endif
    , const std::vector<size_t>& priority_profiles
#ifndef PRUSA
    , const std::vector<std::string>& filament_option_keys
#endif
    )
{
    ConfigurationValidation validation;
    try { run_impl(files, options_json, profiles, transforms_json, technology, "", resources, threads, release_memory, &validation
#ifndef PRUSA
        , filament_count, assignments, plate_id, plate_instances
#else
        , plate_id
#endif
        , priority_profiles
#ifndef PRUSA
        , filament_option_keys
#endif
    ); } catch (const PlacementError& error) {
        validation.model_checked = true;
        validation.error = error.what();
    }
    return validation;
}

STLRepairStats repair_stl(const std::string& file, const std::string& output)
{
    std::lock_guard<std::mutex> guard(mutex);
    if (std::filesystem::exists(std::filesystem::symlink_status(output)))
        throw std::invalid_argument("Repair destination already exists");
    TriangleMesh mesh;
    if (!mesh.ReadSTLFile(file.c_str(), true) || mesh.empty())
        throw std::invalid_argument("Could not repair STL file");
    if (!mesh.write_binary(output.c_str())) throw std::runtime_error("Could not write repaired STL file");
#ifdef PRUSA
    const auto& stats = mesh.stats().repaired_errors;
    return {stats.edges_fixed, stats.degenerate_facets, stats.facets_removed,
            stats.facets_reversed, stats.backwards_edges};
#else
    return {};
#endif
}
indexed_triangle_set load_geometry(const std::string& file)
{
    std::lock_guard<std::mutex> guard(mutex);
    return load({file}).mesh().its;
}

ModelInfo info(const std::string& file)
{
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load({file});
    TriangleMesh mesh = model.mesh();
    const auto box = mesh.bounding_box();
    return {box.min.x(), box.min.y(), box.min.z(), box.max.x(), box.max.y(), box.max.z(),
            mesh.volume(), mesh.facets_count(), mesh.stats().number_of_parts, mesh.stats().manifold()};
}

#ifndef PRUSA
static ThumbnailData model_thumbnail(const TriangleMesh& mesh, int width, int height,
    const std::string& view, const std::array<int, 4>& background, const std::array<int, 3>& model_color,
    const std::vector<std::array<int, 3>>& face_colors)
{
    if (mesh.its.vertices.empty() || mesh.its.indices.empty()) throw std::invalid_argument("Empty model geometry");
    std::vector<Vec3d> projected;
    projected.reserve(mesh.its.vertices.size());
    Vec2d low = Vec2d::Constant(std::numeric_limits<double>::infinity());
    Vec2d high = Vec2d::Constant(-std::numeric_limits<double>::infinity());
    const double root2 = std::sqrt(2.0), root3 = std::sqrt(3.0), root6 = std::sqrt(6.0);
    for (const auto& vertex : mesh.its.vertices) {
        const double x = vertex.x(), y = vertex.y(), z = vertex.z();
        if (!std::isfinite(x) || !std::isfinite(y) || !std::isfinite(z))
            throw std::invalid_argument("Non-finite model geometry");
        Vec3d point = view == "top" ? Vec3d(x, -y, z)
            : Vec3d((x - y) / root2, (x + y - 2 * z) / root6, (x + y + z) / root3);
        low = low.cwiseMin(point.head<2>());
        high = high.cwiseMax(point.head<2>());
        projected.push_back(point);
    }
    const Vec2d extent = high - low;
    if (extent.x() <= 0 || extent.y() <= 0) throw std::invalid_argument("Model has no visible area");
    const double scale = std::min((width * 0.9) / extent.x(), (height * 0.9) / extent.y());
    const Vec2d center = (low + high) / 2;
    for (auto& point : projected) {
        point.x() = width / 2.0 + (point.x() - center.x()) * scale;
        // Orca encodes ThumbnailData from the bottom row up.
        point.y() = height / 2.0 - (point.y() - center.y()) * scale;
    }
    const size_t pixels_count = size_t(width) * size_t(height);
    std::string pixels(pixels_count * 4, '\0');
    for (size_t i = 0; i < pixels_count; ++i)
        for (size_t channel = 0; channel < 4; ++channel)
            pixels[i * 4 + channel] = char(background[channel]);
    std::vector<double> depth(pixels_count, -std::numeric_limits<double>::infinity());
    const auto edge = [](const Vec3d& a, const Vec3d& b, double x, double y) {
        return (x - a.x()) * (b.y() - a.y()) - (y - a.y()) * (b.x() - a.x());
    };
    const Vec3d light = view == "top" ? Vec3d(0, 0, 1) : Vec3d(1 / root3, 1 / root3, 1 / root3);
    for (size_t face_index = 0; face_index < mesh.its.indices.size(); ++face_index) {
        const auto& face = mesh.its.indices[face_index];
        const auto& color = face_colors.empty() ? model_color : face_colors[face_index];
        const Vec3d& a = projected[face[0]];
        const Vec3d& b = projected[face[1]];
        const Vec3d& c = projected[face[2]];
        const double area = edge(a, b, c.x(), c.y());
        if (std::abs(area) < 1e-12) continue;
        Vec3d normal = (mesh.its.vertices[face[1]] - mesh.its.vertices[face[0]]).cast<double>().cross(
            (mesh.its.vertices[face[2]] - mesh.its.vertices[face[0]]).cast<double>());
        if (normal.squaredNorm() == 0) continue;
        const int shade = int(105 + 120 * std::abs(normal.normalized().dot(light)));
        const int left = std::max(0, int(std::floor(std::min({a.x(), b.x(), c.x()}))));
        const int right = std::min(width - 1, int(std::ceil(std::max({a.x(), b.x(), c.x()}))));
        const int top = std::max(0, int(std::floor(std::min({a.y(), b.y(), c.y()}))));
        const int bottom = std::min(height - 1, int(std::ceil(std::max({a.y(), b.y(), c.y()}))));
        for (int y = top; y <= bottom; ++y) for (int x = left; x <= right; ++x) {
            const double w0 = edge(b, c, x + 0.5, y + 0.5) / area;
            const double w1 = edge(c, a, x + 0.5, y + 0.5) / area;
            const double w2 = 1 - w0 - w1;
            if (w0 < 0 || w1 < 0 || w2 < 0) continue;
            const size_t i = size_t(y) * size_t(width) + size_t(x);
            const double z = w0 * a.z() + w1 * b.z() + w2 * c.z();
            if (z <= depth[i]) continue;
            depth[i] = z;
            for (size_t channel = 0; channel < 3; ++channel)
                pixels[i * 4 + channel] = char(shade * color[channel] / 255);
            pixels[i * 4 + 3] = char(255);
        }
    }
    ThumbnailData thumbnail;
    thumbnail.set(width, height);
    std::copy(pixels.begin(), pixels.end(), thumbnail.pixels.begin());
    return thumbnail;
}

std::string render_model_png(const std::string& file, int width, int height,
                                const std::string& view, const std::array<int, 4>& background,
                                const std::array<int, 3>& model_color, bool material_colors,
                                const std::vector<std::string>& material_palette, bool prusa_project)
{
    if (width < 32 || width > 4096 || height < 32 || height > 4096)
        throw std::invalid_argument("Invalid preview dimensions");
    if (view != "top" && view != "isometric") throw std::invalid_argument("Invalid preview view");
    for (int channel : background)
        if (channel < 0 || channel > 255) throw std::invalid_argument("Invalid preview background");
    for (int channel : model_color)
        if (channel < 0 || channel > 255) throw std::invalid_argument("Invalid preview model color");
    std::lock_guard<std::mutex> guard(mutex);
    Model model;
    if (material_colors && prusa_project) {
        DynamicPrintConfig config;
        ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Enable);
        if (!load_3mf(file.c_str(), config, substitutions, &model, true))
            throw std::invalid_argument("Could not read Prusa 3MF project");
    } else {
        model = load({file});
    }
    model.add_default_instances();
    TriangleMesh mesh;
    std::vector<std::array<int, 3>> face_colors;
    if (!material_colors) {
        mesh = model.mesh();
    } else {
        if (!boost::algorithm::iends_with(file, ".3mf"))
            throw std::invalid_argument("Material colors require a 3MF project");
        if (material_palette.empty())
            throw std::invalid_argument("The 3MF project has no material colors");
        std::vector<std::optional<std::array<int, 3>>> palette;
        for (const auto& color : material_palette) {
            if ((color.size() != 7 && color.size() != 9) || color[0] != '#' ||
                !std::all_of(color.begin() + 1, color.end(), [](unsigned char ch) { return std::isxdigit(ch); })) {
                palette.emplace_back(std::nullopt);
                continue;
            }
            palette.emplace_back(std::array<int, 3>{std::stoi(color.substr(1, 2), nullptr, 16),
                                                    std::stoi(color.substr(3, 2), nullptr, 16),
                                                    std::stoi(color.substr(5, 2), nullptr, 16)});
        }
        for (const auto* object : model.objects)
            for (const auto* instance : object->instances)
                for (const auto* volume : object->volumes) {
                    if (!volume->is_model_part()) continue;
                    const auto append = [&](const indexed_triangle_set& triangles, int slot) {
                        if (triangles.indices.empty()) return;
                        if (slot < 1 || size_t(slot) > palette.size() || !palette[slot - 1])
                            throw std::invalid_argument("The 3MF project references a material without a color");
                        TriangleMesh part(triangles);
                        part.transform(instance->get_matrix() * volume->get_matrix());
                        face_colors.insert(face_colors.end(), part.its.indices.size(), *palette[slot - 1]);
                        mesh.merge(part);
                    };
                    if (volume->mmu_segmentation_facets.empty()) {
                        append(volume->mesh().its, volume->extruder_id());
                    } else {
                        std::vector<indexed_triangle_set> facets;
                        volume->mmu_segmentation_facets.get_facets(*volume, facets);
                        for (size_t slot = 0; slot < facets.size(); ++slot)
                            append(facets[slot], slot == 0 ? volume->extruder_id() : int(slot));
                    }
                }
    }
    auto thumbnail = model_thumbnail(mesh, width, height, view, background, model_color, face_colors);
    const auto png = GCodeThumbnails::compress_thumbnail(thumbnail, GCodeThumbnailsFormat::PNG);
    if (!png || !png->data || !png->size) throw std::runtime_error("Failed to encode model preview");
    return std::string(static_cast<const char*>(png->data), png->size);
}


void export_sliced_plate(Model& model, DynamicPrintConfig& config, PlateData& plate, const std::string& output)
{
    const auto& printer = config.opt_string("printer_model");
    if (printer.empty() || printer.find_first_of("/\\") != std::string::npos)
        throw std::invalid_argument("Invalid printer model for G-code 3MF export");
    if (printer.rfind("Bambu Lab ", 0) == 0) {
        const auto path = std::filesystem::u8path(resources_dir()) / "BBL" / "machine" / (printer + ".json");
        std::ifstream profile(path);
        if (!profile) throw std::invalid_argument("Missing Orca machine model for " + printer);
        plate.printer_model_id = configuration::json::parse(profile).at("model_id").get<std::string>();
    }
    const auto* colors = config.option<ConfigOptionStrings>("filament_colour");
    const auto* ids = config.option<ConfigOptionStrings>("filament_ids");
    for (auto& filament : plate.slice_filaments_info) {
        std::string display;
        filament.type = config.get_filament_type(display, filament.id);
        if (ids && !ids->empty()) filament.filament_id = ids->get_at(filament.id);
        if (colors && !colors->empty()) filament.color = colors->get_at(filament.id);
    }
    for (size_t i = 0; i < model.objects.size(); ++i)
        for (size_t j = 0; j < model.objects[i]->instances.size(); ++j)
            if (model.objects[i]->instances[j]->printable)
                plate.objects_and_instances.emplace_back(i, j);

    auto thumbnail = model_thumbnail(model.mesh(), 512, 512, "isometric", {255,255,255,0}, {255,255,255}, {});
    StoreParams params;
    params.path = output;
    params.model = &model;
    params.config = &config;
    params.plate_data_list = {&plate};
    params.thumbnail_data = {&thumbnail};
    params.strategy = SaveStrategy::Zip64 | SaveStrategy::Silence | SaveStrategy::SkipModel |
                      SaveStrategy::WithGcode | SaveStrategy::SkipAuxiliary;
    if (!store_bbs_3mf(params)) throw std::runtime_error("Cannot export sliced Orca 3MF");
}

PreparedMesh prepare_mesh(const std::string& file, const std::string& output_path,
                          const std::vector<std::pair<std::string, std::optional<double>>>& operations)
{
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load({file});
    model.add_default_instances();
    if (model.objects.size() != 1 || model.objects.front()->volumes.size() != 1 || model.objects.front()->instances.size() != 1)
        throw std::invalid_argument("Mesh preparation requires one object and one instance");
    auto* object = model.objects.front();
    auto* volume = object->volumes.front();
    auto* instance = object->instances.front();
    const Transform3d original = instance->get_matrix() * volume->get_matrix();
    for (const auto& [operation, value] : operations) {
        if (operation == "auto_orient" && !value) orientation::orient(object);
        else if (operation == "rotate_z") {
            if (!value || !std::isfinite(*value)) throw std::invalid_argument("Rotation must be finite");
            object->rotate(std::remainder(*value, 360.) * (3.14159265358979323846 / 180.), Z);
        } else if (operation == "center" && !value) {
            object->ensure_on_bed();
            model.center_instances_around_point(Vec2d(0, 0));
        } else throw std::invalid_argument("Unsupported mesh operation: " + operation);
    }
    const Transform3d transform = instance->get_matrix() * volume->get_matrix() * original.inverse();
    TriangleMesh mesh = model.mesh();
    const auto box = mesh.bounding_box();
    PreparedMesh result;
    result.info = {box.min.x(), box.min.y(), box.min.z(), box.max.x(), box.max.y(), box.max.z(),
                   mesh.volume(), mesh.facets_count(), mesh.stats().number_of_parts, mesh.stats().manifold()};
    for (size_t row = 0; row < 4; ++row)
        for (size_t column = 0; column < 4; ++column)
            result.transform[row][column] = transform.matrix()(row, column);
    if (!mesh.write_binary(output_path.c_str())) throw std::runtime_error("Could not write STL mesh");
    return result;
}
#endif

void export_project(const std::vector<std::string>& files, const std::string& output_path)
{
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load(files);
    DynamicPrintConfig config;
#ifdef PRUSA
    const bool ok = store_3mf(output_path.c_str(), &model, &config, true);
#else
    StoreParams params;
    params.path = output_path.c_str();
    params.model = &model;
    params.config = &config;
    const bool ok = store_bbs_3mf(params);
#endif
    if (!ok) throw std::runtime_error("Cannot write 3MF project");
}

void create_project(const std::string& project_json, const std::string& output_path)
{
    std::lock_guard<std::mutex> guard(mutex);
    const auto project = configuration::json::parse(project_json);
    DynamicPrintConfig config = project_config(project);
    auto plates = project.at("plates");
    if (!plates.is_array() || plates.empty()) throw std::invalid_argument("At least one plate is required");
    std::sort(plates.begin(), plates.end(), [](const auto& left, const auto& right) {
        return left.at("plate_id").template get<size_t>() < right.at("plate_id").template get<size_t>();
    });
#ifdef PRUSA
    if (plates.size() > MultipleBeds::get_max_beds()) throw std::invalid_argument("Too many Prusa plates");
    const auto* bed_shape = config.option<ConfigOptionPoints>("bed_shape");
    MultipleBeds beds;
#else
    const auto* bed_shape = config.option<ConfigOptionPoints>("printable_area");
#endif
    if (plates.size() > 1 && (!bed_shape || bed_shape->values.size() < 3))
        throw std::invalid_argument("Multiple plates require a printer bed shape");
    BoundingBoxf bed;
#ifndef PRUSA
    Vec2d bed_size = Vec2d::Zero();
#endif
    if (bed_shape && !bed_shape->values.empty()) {
        bed = BoundingBoxf(bed_shape->values);
        if (bed.size().x() <= 0 || bed.size().y() <= 0) throw std::invalid_argument("Invalid printer bed shape");
#ifdef PRUSA
        beds.update_build_volume(bed);
#else
        bed_size = bed.size();
#endif
    }
#ifndef PRUSA
    std::vector<std::unique_ptr<PlateData>> plate_data;
    StoreParams params;
#endif
    Model model;
    for (size_t index = 0; index < plates.size(); ++index) {
        const auto& plate = plates[index];
        if (plate.at("plate_id").get<size_t>() != index + 1)
            throw std::invalid_argument("Plate IDs must be consecutive from 1");
#ifdef PRUSA
        if (!plate.at("name").is_null()) throw std::invalid_argument("Prusa does not support plate names");
        const Vec3d shift = beds.get_bed_translation(int(index));
#else
        const size_t columns = size_t(std::ceil(std::sqrt(double(plates.size()))));
        const Vec3d shift(double(index % columns) * int(bed_size.x()) * 1.2,
                          -double(index / columns) * int(bed_size.y()) * 1.2, 0.);
        auto data = std::make_unique<PlateData>();
        data->plate_index = int(index);
        if (!plate.at("name").is_null()) data->plate_name = plate.at("name").get<std::string>();
#endif
        for (const auto& specification : plate.at("objects")) {
            auto* object = model.add_object();
            if (!specification.at("name").is_null()) object->name = specification.at("name").get<std::string>();
            for (const auto& part : specification.at("parts")) add_project_part(*object, part);
            if (object->volumes.empty()) throw std::invalid_argument("Project object contains no geometry");
            auto* instance = object->add_instance();
            Transform3d transform = project_transform(specification.at("transform").at("values"));
            transform.translation() += shift;
            Geometry::Transformation placement;
            placement.set_matrix(transform);
            instance->set_transformation(placement);
            if (!instance->get_matrix().matrix().isApprox(transform.matrix(), 1e-8))
                throw std::invalid_argument("Object transform cannot be represented by the slicer");
#ifndef PRUSA
            data->objects_and_instances.emplace_back(int(model.objects.size() - 1), 0);
#endif
        }
#ifndef PRUSA
        params.plate_data_list.push_back(data.get());
        plate_data.push_back(std::move(data));
#endif
    }
#ifdef PRUSA
    const bool ok = store_3mf(output_path.c_str(), &model, &config, true);
#else
    params.path = output_path.c_str();
    params.model = &model;
    params.config = &config;
    const bool ok = store_bbs_3mf(params);
#endif
    if (!ok) throw std::runtime_error("Cannot write 3MF project");
}
}
