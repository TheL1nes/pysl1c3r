#include "print.hpp"
#include "configuration.hpp"
#include "libslic3r/Utils.hpp"
#include "libslic3r/BuildVolume.hpp"
#include "libslic3r/Preset.hpp"
#include "libslic3r/PlaceholderParser.hpp"
#include "libslic3r/MeshBoolean.hpp"
#include <boost/algorithm/string/predicate.hpp>
#ifdef PRUSA
#include "libslic3r/FileReader.hpp"
#include "libslic3r/GCode/GCodeProcessor.hpp"
#include "libslic3r/Format/3mf.hpp"
#include "libslic3r/Format/SLAArchiveFormatRegistry.hpp"
#include "libslic3r/MultipleBeds.hpp"
#include <arrange-wrapper/ArrangeSettingsView.hpp>
#include <arrange-wrapper/ModelArrange.hpp>
#include <arrange-wrapper/SceneBuilder.hpp>
#include <arrange-wrapper/Items/ArrangeItem.hpp>
#include <arrange-wrapper/Tasks/ArrangeTask.hpp>
#else
#include "libslic3r/PresetBundle.hpp"
#include "libslic3r/ClipperUtils.hpp"
#include "libslic3r/Format/bbs_3mf.hpp"
#include "libslic3r/ModelArrange.hpp"
#include "libslic3r/Orient.hpp"
#endif
#include <tbb/task_arena.h>
#include <tbb/scalable_allocator.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <set>
#include <sstream>
#include <limits>
#include <mutex>
#ifdef __GLIBC__
#include <malloc.h>
#endif

namespace slicer_engine {
using namespace Slic3r;
static std::mutex mutex;

STLDiagnostics inspect_geometry(indexed_triangle_set mesh, size_t degenerate_faces, bool check_self_intersections)
{
    for (const auto& vertex : mesh.vertices)
        if (!std::isfinite(vertex.x()) || !std::isfinite(vertex.y()) || !std::isfinite(vertex.z()))
            throw std::invalid_argument("Model contains non-finite vertex coordinates");
    for (const auto& face : mesh.indices)
        for (int i = 0; i < 3; ++i)
            if (face[i] < 0 || static_cast<size_t>(face[i]) >= mesh.vertices.size())
                throw std::invalid_argument("Model triangle index is out of range");
    its_merge_vertices(mesh);
    using Edge = std::pair<std::pair<int, int>, size_t>;
    std::vector<Edge> edges;
    edges.reserve(mesh.indices.size() * 3);
    for (size_t face_index = 0; face_index < mesh.indices.size(); ++face_index) {
        const auto& face = mesh.indices[face_index];
        const auto& a = mesh.vertices[face[0]];
        const auto& b = mesh.vertices[face[1]];
        const auto& c = mesh.vertices[face[2]];
        if ((b - a).cross(c - a).squaredNorm() == 0) ++degenerate_faces;
        for (int i = 0; i < 3; ++i) {
            const auto [first, second] = std::minmax(face[i], face[(i + 1) % 3]);
            edges.emplace_back(std::make_pair(first, second), face_index * 3 + i);
        }
    }
    std::sort(edges.begin(), edges.end());
    size_t open_edges = 0, non_manifold_edges = 0, inconsistent_winding_edges = 0;
    for (auto first = edges.begin(); first != edges.end();) {
        auto last = first + 1;
        while (last != edges.end() && last->first == first->first) ++last;
        const auto count = last - first;
        if (count == 1) ++open_edges;
        else if (count == 2) {
            const auto direction = [&](const Edge& edge) {
                return mesh.indices[edge.second / 3][edge.second % 3] == edge.first.first;
            };
            if (direction(*first) == direction(*(first + 1))) ++inconsistent_winding_edges;
        } else if (count > 2) ++non_manifold_edges;
        first = last;
    }
    std::optional<bool> non_manifold_vertices;
    if (!non_manifold_edges && !degenerate_faces) {
        std::vector<size_t> parent(mesh.indices.size() * 3);
        for (size_t i = 0; i < parent.size(); ++i) parent[i] = i;
        const auto root = [&](size_t index) {
            while (parent[index] != index) {
                parent[index] = parent[parent[index]];
                index = parent[index];
            }
            return index;
        };
        for (auto first = edges.begin(); first != edges.end();) {
            auto last = first + 1;
            while (last != edges.end() && last->first == first->first) ++last;
            if (last - first == 2) {
                const auto corners = [&](const Edge& edge) {
                    const auto start = edge.second;
                    const auto end = (start / 3) * 3 + (start + 1) % 3;
                    return mesh.indices[start / 3][start % 3] == edge.first.first
                        ? std::make_pair(start, end) : std::make_pair(end, start);
                };
                const auto a = corners(*first), b = corners(*(first + 1));
                parent[root(a.first)] = root(b.first);
                parent[root(a.second)] = root(b.second);
            }
            first = last;
        }
        std::vector<size_t> first_corner(mesh.vertices.size(), parent.size());
        bool invalid = false;
        for (size_t face_index = 0; face_index < mesh.indices.size() && !invalid; ++face_index) {
            for (size_t corner = 0; corner < 3; ++corner) {
                const auto vertex = mesh.indices[face_index][corner];
                const auto index = face_index * 3 + corner;
                if (first_corner[vertex] == parent.size()) first_corner[vertex] = index;
                else if (root(first_corner[vertex]) != root(index)) { invalid = true; break; }
            }
        }
        non_manifold_vertices = invalid;
    }
    std::optional<bool> disconnected;
    if (!non_manifold_edges) disconnected = its_is_splittable(mesh);
    std::optional<bool> self_intersections;
    if (check_self_intersections && !mesh.indices.empty() && !non_manifold_edges &&
        non_manifold_vertices == false && !inconsistent_winding_edges && !degenerate_faces) {
        auto converted = MeshBoolean::cgal::triangle_mesh_to_cgal(mesh);
        if (MeshBoolean::cgal::cgal_to_indexed_triangle_set(*converted).indices.size() == mesh.indices.size())
            self_intersections = MeshBoolean::cgal::does_self_intersect(*converted);
    }
    std::optional<bool> outward_orientation;
    if (!mesh.indices.empty() && !open_edges && !non_manifold_edges &&
        !inconsistent_winding_edges && !degenerate_faces && disconnected == false && self_intersections == false) {
        const Vec3d origin = mesh.vertices.front().cast<double>();
        double sum = 0, compensation = 0, magnitude = 0;
        for (const auto& face : mesh.indices) {
            const Vec3d a = mesh.vertices[face[0]].cast<double>() - origin;
            const Vec3d b = mesh.vertices[face[1]].cast<double>() - origin;
            const Vec3d c = mesh.vertices[face[2]].cast<double>() - origin;
            const double term = a.dot(b.cross(c));
            magnitude += std::abs(term);
            const double adjusted = term - compensation;
            const double next = sum + adjusted;
            compensation = (next - sum) - adjusted;
            sum = next;
        }
        if (std::isfinite(sum) && std::isfinite(magnitude) &&
            std::abs(sum) > magnitude * std::numeric_limits<double>::epsilon() * 64)
            outward_orientation = sum > 0;
    }
    return {open_edges, non_manifold_edges, non_manifold_vertices, inconsistent_winding_edges, degenerate_faces, disconnected, outward_orientation, self_intersections};
}

#ifdef PRUSA
STLDiagnostics inspect_stl(const std::string& file, bool check_self_intersections)
{
    std::lock_guard<std::mutex> guard(mutex);
    std::ifstream input(file, std::ios::binary);
    if (!input) throw std::invalid_argument("Could not read STL file");
    constexpr size_t header_size = 84;
    constexpr size_t facet_size = 50;
    constexpr size_t count_offset = header_size - sizeof(std::uint32_t);
    std::array<unsigned char, 512> sample{};
    input.read(reinterpret_cast<char*>(sample.data()), sample.size());
    const auto sampled = input.gcount();
    if (sampled >= header_size) {
        const bool has_binary_control = std::any_of(sample.begin(), sample.begin() + sampled, [](unsigned char c) {
            return c < 32 && c != '\t' && c != '\n' && c != '\r' && c != '\f';
        });
        constexpr size_t parser_sample_size = 128;
        const auto parser_sample_end = std::min<size_t>(sampled, header_size + parser_sample_size);
        const bool parser_detects_binary = std::any_of(sample.begin() + header_size, sample.begin() + parser_sample_end,
            [](unsigned char c) { return c > 127; });
        if (has_binary_control || parser_detects_binary) {
            const std::uint64_t facets = std::uint64_t(sample[count_offset]) | (std::uint64_t(sample[count_offset + 1]) << 8)
                | (std::uint64_t(sample[count_offset + 2]) << 16) | (std::uint64_t(sample[count_offset + 3]) << 24);
            if (std::filesystem::file_size(file) != header_size + facets * facet_size)
                throw std::invalid_argument("Binary STL facet count does not match file size");
        }
    }
    stl_file stl;
    if (!stl_open(&stl, file.c_str())) throw std::invalid_argument("Could not read STL file");
    stl_check_facets_exact(&stl);
    indexed_triangle_set mesh;
    stl_generate_shared_vertices(&stl, mesh);
    return inspect_geometry(std::move(mesh), stl.stats.degenerate_facets, check_self_intersections);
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
    const auto& stats = mesh.stats().repaired_errors;
    return {stats.edges_fixed, stats.degenerate_facets, stats.facets_removed,
            stats.facets_reversed, stats.backwards_edges};
}

std::vector<GCodeMove> read_gcode_moves(const std::string& file, std::optional<unsigned int> layer)
{
    std::lock_guard<std::mutex> guard(mutex);
    GCodeProcessor processor;
    processor.process_file(file);
    const auto& moves = processor.get_result().moves;
    std::vector<GCodeMove> result;
    for (size_t i = 1; i < moves.size(); ++i) {
        const auto& move = moves[i];
        if (layer && move.layer_id != *layer) continue;
        if (move.type != EMoveType::Travel && move.type != EMoveType::Extrude) continue;
        const auto& start = moves[i - 1].position;
        const auto& end = move.position;
        result.push_back({move.layer_id, move.extruder_id, move.type == EMoveType::Extrude,
                          {start.x(), start.y(), start.z()}, {end.x(), end.y(), end.z()}});
    }
    return result;
}
#endif

static Model load(const std::vector<std::string>& files, int plate_id = 0)
{
    if (files.empty()) throw std::invalid_argument("At least one model is required");
#ifndef PRUSA
    set_temporary_dir(std::filesystem::temp_directory_path().string());
#endif
    Model model;
    for (const auto& file : files) {
        if (!std::filesystem::is_regular_file(file)) throw std::invalid_argument("Model does not exist: " + file);
#ifdef PRUSA
        if (plate_id != 0) throw std::invalid_argument("Prusa plate selection is unavailable");
        Model part = FileReader::load_model(file);
#else
        constexpr double step_linear_deflection_mm = 0.003;
        constexpr double step_angular_deflection_rad = 0.5;
        const auto strategy = LoadStrategy::AddDefaultInstances | LoadStrategy::LoadModel;
        Model part = boost::algorithm::iends_with(file, ".step") || boost::algorithm::iends_with(file, ".stp")
            ? Model::read_from_step(file, strategy, nullptr, nullptr, nullptr,
                step_linear_deflection_mm, step_angular_deflection_rad, false)
            : Model::read_from_file(file, nullptr, nullptr, strategy, nullptr, nullptr,
                nullptr, nullptr, nullptr, nullptr, nullptr, plate_id);
#endif
        for (const auto* object : part.objects) model.add_object(*object);
    }
    if (model.objects.empty()) throw std::invalid_argument("Empty model");
    return model;
}

#ifndef PRUSA
ModelGeometryDiagnostics inspect_model_geometry(const std::string& file, bool check_self_intersections, bool check_placed_surfaces)
{
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load({file});
    ModelGeometryDiagnostics result;
    indexed_triangle_set placed_mesh;
    bool placement_checkable = true;
    for (size_t object_index = 0; object_index < model.objects.size(); ++object_index) {
        const auto* object = model.objects[object_index];
        for (size_t part_index = 0; part_index < object->volumes.size(); ++part_index) {
            const auto* part = object->volumes[part_index];
            if (!part->is_model_part()) continue;
            if (part->mesh().its.indices.empty()) throw std::invalid_argument("Model part has no triangles");
            auto diagnostics = inspect_geometry(part->mesh().its, 0, check_self_intersections || check_placed_surfaces);
            if (check_placed_surfaces) {
                if (diagnostics.self_intersections != false) placement_checkable = false;
                if (object->instances.empty()) placement_checkable = false;
                for (const auto* instance : object->instances) {
                    const Transform3d transform = instance->get_matrix() * part->get_matrix();
                    if (!transform.matrix().allFinite() || !std::isfinite(transform.linear().determinant()) ||
                        transform.linear().determinant() == 0.) {
                        placement_checkable = false;
                        continue;
                    }
                    TriangleMesh transformed(part->mesh().its);
                    transformed.transform(transform, true);
                    if (std::any_of(transformed.its.vertices.begin(), transformed.its.vertices.end(),
                                    [](const auto& vertex) { return !vertex.allFinite(); }) ||
                        inspect_geometry(transformed.its, 0, true).self_intersections != false) {
                        placement_checkable = false;
                        continue;
                    }
                    its_merge(placed_mesh, transformed.its);
                }
            }
            if (!check_self_intersections) diagnostics.self_intersections.reset();
            result.parts.push_back({object_index, object->name, part_index, part->name, diagnostics});
        }
    }
    if (result.parts.empty()) throw std::invalid_argument("Model contains no model parts");
    if (check_placed_surfaces && placement_checkable && !placed_mesh.indices.empty()) {
        auto converted = MeshBoolean::cgal::triangle_mesh_to_cgal(placed_mesh);
        if (MeshBoolean::cgal::cgal_to_indexed_triangle_set(*converted).indices.size() == placed_mesh.indices.size())
            result.placed_surface_intersections = MeshBoolean::cgal::does_self_intersect(*converted);
    }
    return result;
}

std::string resolve_orca_bed_type(const std::string& printer_model, const std::string& model_id,
                                   const std::string& default_bed_type)
{
    std::lock_guard<std::mutex> guard(mutex);
    PresetBundle bundle;
    auto& printer = bundle.printers.get_edited_preset();
    printer.config.set_key_value("printer_model", new ConfigOptionString(printer_model));
    printer.config.set_key_value("default_bed_type", new ConfigOptionString(default_bed_type));
    VendorProfile::PrinterModel model;
    model.name = printer_model;
    model.model_id = model_id;
    bundle.vendors["printer"].models.push_back(std::move(model));
    return ConfigOptionEnum<BedType>(printer.get_default_bed_type(&bundle)).serialize();
}

std::string resolve_orca_preset(const std::string& file, const std::string& type)
{
    std::lock_guard<std::mutex> guard(mutex);
    DynamicPrintConfig config;
    ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Disable);
    std::map<std::string, std::string> values;
    std::string error;
    if (config.load_from_json(file, substitutions, true, values, error) != 0)
        throw std::invalid_argument("Invalid profile: " + error);
    if (values["type"] != type) throw std::invalid_argument("Profile type does not match file");
    Preset::Type preset_type;
    if (type == "machine") preset_type = Preset::TYPE_PRINTER;
    else if (type == "process") preset_type = Preset::TYPE_PRINT;
    else if (type == "filament") preset_type = Preset::TYPE_FILAMENT;
    else throw std::invalid_argument("Invalid profile type");
    PresetBundle bundle;
    if (!bundle.resolve_preset_config(config, preset_type, file,
            ForwardCompatibilitySubstitutionRule::Disable, error, true))
        throw OrcaConfigurationError(error);
    std::ostringstream output;
    config.save_to_json(output, values["name"], "system", "");
    return output.str();
}
#endif

static DynamicPrintConfig load_configuration(const std::string& technology,
                                              const std::vector<std::string>& profiles,
                                              const std::string& options_json,
                                              size_t filament_count = 0)
{
    if (filament_count > profiles.size()) throw std::invalid_argument("Invalid filament profile count");
    DynamicPrintConfig config;
#ifdef PRUSA
    if (technology == "sla") config.apply(SLAFullPrintConfig(), true);
    else
#endif
        config.apply(FullPrintConfig(), true);
    size_t index = 0;
#ifndef PRUSA
    std::vector<DynamicPrintConfig> filament_configs;
    filament_configs.reserve(filament_count);
#endif
    for (const auto& profile : profiles) {
        if (!std::filesystem::is_regular_file(profile)) throw std::invalid_argument("Profile does not exist: " + profile);
#ifdef PRUSA
        config.load(profile, ForwardCompatibilitySubstitutionRule::Disable);
#else
        ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Disable);
        std::map<std::string, std::string> values;
        std::string reason;
        DynamicPrintConfig filament;
        DynamicPrintConfig& destination = filament_count > 1 && index >= profiles.size() - filament_count
            ? filament : config;
        if (destination.load_from_json(profile, substitutions, true, values, reason) != 0)
            throw std::invalid_argument("Invalid profile: " + reason);
        if (&destination == &filament) filament_configs.emplace_back(std::move(filament));
#endif
        ++index;
    }
#ifndef PRUSA
    if (filament_count > 1) {
        for (const auto& key : Preset::filament_options()) {
            if (key == "compatible_prints" || key == "compatible_printers") continue;
            auto* destination = config.option(key, false);
            if (!destination) continue;
            if (destination->is_scalar()) {
                if (const auto* source = filament_configs.front().option(key)) destination->set(source);
            } else {
                auto* values = static_cast<ConfigOptionVectorBase*>(destination);
                values->resize(filament_count);
                for (size_t i = 0; i < filament_count; ++i)
                    if (const auto* source = filament_configs[i].option(key)) values->set_at(source, i, 0);
            }
        }
        auto* self_index = config.option<ConfigOptionInts>("filament_self_index");
        self_index->values.resize(filament_count);
        for (size_t i = 0; i < filament_count; ++i)
            self_index->values[i] = static_cast<int>(i + 1);
    }
#endif
    configuration::apply_json(config, options_json);
#ifndef PRUSA
    const auto overrides = configuration::json::parse(options_json);
    auto* colours = config.option<ConfigOptionStrings>("filament_colour");
    const auto* diameters = config.option<ConfigOptionFloats>("filament_diameter");
    if (colours && diameters && colours->size() < diameters->size()) {
        if (colours->empty())
            throw OrcaConfigurationError("At least one filament colour is required");
        colours->resize(diameters->size());
    }
    auto* variants = config.option<ConfigOptionStrings>("filament_extruder_variant");
    auto* self_index = config.option<ConfigOptionInts>("filament_self_index");
    const auto* variant_default = static_cast<const ConfigOptionStrings*>(
        config.def()->get("filament_extruder_variant")->default_value.get());
    const auto* index_default = static_cast<const ConfigOptionInts*>(
        config.def()->get("filament_self_index")->default_value.get());
    if (diameters && diameters->size() > 1 && variants && self_index && variant_default && index_default) {
        const size_t count = diameters->size();
        if (!variant_default->values.empty() && variants->size() < count)
            variants->values.resize(count, variant_default->values.front());
        if (!overrides.contains("filament_self_index") && self_index->values == index_default->values &&
            variants->values.size() == count) {
            self_index->values.resize(count);
            for (size_t i = 0; i < count; ++i) self_index->values[i] = static_cast<int>(i + 1);
        }
    }
    if (diameters && diameters->size() == 1 && variants && self_index && index_default &&
        !overrides.contains("filament_self_index") && self_index->values == index_default->values)
        self_index->values.resize(variants->size(), 1);
    if (diameters && variants && self_index && variants->size() == self_index->size() &&
        std::all_of(self_index->values.begin(), self_index->values.end(),
                    [diameters](int index) { return index >= 1 && static_cast<size_t>(index) <= diameters->size(); }))
        normalize_filament_values_to_variants(config);
    auto* matrix = config.option<ConfigOptionFloats>("flush_volumes_matrix");
    const auto* multiplier = config.option<ConfigOptionFloats>("flush_multiplier");
    const auto* matrix_definition = config.def()->get("flush_volumes_matrix");
    const auto* default_matrix = static_cast<const ConfigOptionFloats*>(matrix_definition->default_value.get());
    if (!overrides.contains("flush_volumes_matrix") &&
        colours && matrix && multiplier && default_matrix &&
        matrix->values == default_matrix->values && !multiplier->empty()) {
        const size_t count = colours->size();
        const size_t old_count = size_t(std::sqrt(matrix->size()));
        if (old_count * old_count == matrix->size() && count <= old_count &&
            matrix->size() != count * count * multiplier->size()) {
            std::vector<double> resized(count * count * multiplier->size());
            for (size_t head = 0; head < multiplier->size(); ++head)
                for (size_t from = 0; from < count; ++from)
                    for (size_t to = 0; to < count; ++to)
                        resized[head * count * count + from * count + to] =
                            matrix->values[from * old_count + to];
            matrix->values = std::move(resized);
        }
    }
#endif
    return config;
}

#ifndef PRUSA
static std::string manual_filament_map_error(const DynamicPrintConfig& config)
{
    const auto* mode = config.option<ConfigOptionEnum<FilamentMapMode>>("filament_map_mode");
    if (!mode || (mode->value != fmmManual && mode->value != fmmNozzleManual)) return {};
    const auto* mapping = config.option<ConfigOptionInts>("filament_map");
    const auto* filaments = config.option<ConfigOptionFloats>("filament_diameter");
    const auto* nozzles = config.option<ConfigOptionFloats>("nozzle_diameter");
    if (!mapping || !filaments || !nozzles || mapping->size() != filaments->size() ||
        std::any_of(mapping->values.begin(), mapping->values.end(),
                    [nozzles](int extruder) { return extruder < 1 || static_cast<size_t>(extruder) > nozzles->size(); }))
        return "filament_map: Manual filament mapping requires one available extruder number per filament";
    return {};
}

static std::map<std::string, std::string> orca_configuration_errors(const DynamicPrintConfig& config)
{
    std::map<std::string, std::string> errors;
    for (const char* name : {"flush_volumes_matrix", "flush_multiplier", "flush_multiplier_fast"}) {
        const auto* values = config.option<ConfigOptionFloats>(name);
        if (values && std::any_of(values->values.begin(), values->values.end(),
                                  [](double value) { return !std::isfinite(value) || value < 0.; }))
            errors.emplace(name, "Purge values must be finite and non-negative");
    }
    const auto* variants = config.option<ConfigOptionStrings>("filament_extruder_variant");
    const auto* indices = config.option<ConfigOptionInts>("filament_self_index");
    const auto* diameters = config.option<ConfigOptionFloats>("filament_diameter");
    if (variants && diameters &&
        (!indices || indices->size() != variants->size() ||
         std::any_of(indices->values.begin(), indices->values.end(),
                     [diameters](int index) { return index < 1 || static_cast<size_t>(index) > diameters->size(); })))
        errors.emplace("filament_self_index", "Assign each filament variant to an available filament slot");
    return errors;
}

static arrangement::ArrangePolygons bed_exclusions(const DynamicPrintConfig& config)
{
    arrangement::ArrangePolygons exclusions;
    for (const auto& excluded : get_bed_excluded_regions(config)) {
        if (excluded.z_max <= EPSILON)
            continue;
        arrangement::ArrangePolygon region;
        region.poly.contour = excluded.polygon;
        region.bed_idx = 0;
        region.is_virt_object = true;
        region.height = 1;
        exclusions.emplace_back(std::move(region));
    }
    return exclusions;
}
#endif

static bool model_fits_build_volume(const Model& model, const DynamicPrintConfig& config)
{
    const auto* bed = config.option<ConfigOptionPoints>(
#ifdef PRUSA
        "bed_shape"
#else
        "printable_area"
#endif
    );
    if (!bed || bed->values.empty()) throw std::invalid_argument("A build plate is required");
#ifdef PRUSA
    BuildVolume volume(bed->values, config.opt_float("max_print_height"));
#else
    const auto* areas = config.option<ConfigOptionPointsGroups>("extruder_printable_area");
    const auto* heights = config.option<ConfigOptionFloats>("extruder_printable_height");
    BuildVolume volume(bed->values, config.opt_float("printable_height"),
        areas ? areas->values : std::vector<std::vector<Vec2d>>{},
        heights ? heights->values : std::vector<double>{});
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
    if (mesh.empty() || volume.object_state(mesh.its, Transform3f::Identity(), false, false) != BuildVolume::ObjectState::Inside)
        return false;
#ifndef PRUSA
    const auto exclusions = bed_exclusions(config);
    if (!exclusions.empty()) {
        const auto projection = mesh.horizontal_projection();
        for (const auto& polygon : projection)
            for (const auto& exclusion : exclusions)
                if (!intersection_ex(polygon, exclusion.poly).empty()) return false;
    }
#endif
    return true;
}

#ifdef PRUSA
static bool model_fits_sla_display(const Model& model, const DynamicPrintConfig& config)
{
    const double width = config.opt_float("display_width");
    const double height = config.opt_float("display_height");
    for (const auto* object : model.objects) {
        for (size_t index = 0; index < object->instances.size(); ++index) {
            if (!object->instances[index]->printable) continue;
            const auto bounds = object->instance_bounding_box(index);
            if (bounds.defined && (bounds.min.x() < -EPSILON || bounds.min.y() < -EPSILON ||
                bounds.max.x() > width + EPSILON || bounds.max.y() > height + EPSILON))
                return false;
        }
    }
    return true;
}
#endif

static void check_profile_printer(const Preset& profile, const PresetWithVendorProfile& printer,
                                  const DynamicPrintConfig& extra, const std::string& setting,
                                  ProfileCompatibility& result)
{
    const auto* names = profile.config.option<ConfigOptionStrings>("compatible_printers");
    const auto& condition = profile.compatible_printers_condition();
    if ((!names || names->values.empty()) && !condition.empty()) {
        try { PlaceholderParser::evaluate_boolean_expression(condition, printer.preset.config, &extra); }
        catch (const std::runtime_error&) { result.checked = false; return; }
    }
    if (!is_compatible_with_printer(PresetWithVendorProfile(profile, nullptr), printer, &extra))
        result.errors.emplace_back(setting, "Profile is incompatible with the selected printer");
}

static void check_profile_process(const Preset& profile, const PresetWithVendorProfile& process,
                                  const PresetWithVendorProfile& printer, const std::string& setting,
                                  const std::string& message, ProfileCompatibility& result)
{
    const auto* names = profile.config.option<ConfigOptionStrings>("compatible_prints");
    const auto& condition = profile.compatible_prints_condition();
    if ((!names || names->values.empty()) && !condition.empty()) {
        try { PlaceholderParser::evaluate_boolean_expression(condition, process.preset.config); }
        catch (const std::runtime_error&) { result.checked = false; return; }
    }
    if (!is_compatible_with_print(PresetWithVendorProfile(profile, nullptr), process, printer))
        result.errors.emplace_back(setting, message);
}

static void center_model(Model& model, const configuration::json& transforms, const Vec2d& fallback)
{
    Vec2d center = fallback;
    if (const auto it = transforms.find("center"); it != transforms.end()) {
        if (!it->is_array() || it->size() != 2 ||
            !(*it)[0].is_number() || !(*it)[1].is_number())
            throw std::invalid_argument("Center requires two finite coordinates");
        center = Vec2d((*it)[0].get<double>(), (*it)[1].get<double>());
        if (!center.allFinite()) throw std::invalid_argument("Center requires two finite coordinates");
    }
    model.center_instances_around_point(center);
}

static bool apply_geometry_transform(Model& model, const std::string& key, const std::string& value)
{
    if (key == "scale") {
        const double factor = std::stod(value);
        if (!std::isfinite(factor) || factor <= 0) throw std::invalid_argument("Invalid scale");
        for (auto* object : model.objects) object->scale(factor);
    } else if (key == "rotate" || key == "rotate_x" || key == "rotate_y") {
        const double radians = std::stod(value) * 3.14159265358979323846 / 180.;
        if (!std::isfinite(radians)) throw std::invalid_argument("Invalid rotation");
        for (auto* object : model.objects) object->rotate(radians, key == "rotate_x" ? X : key == "rotate_y" ? Y : Z);
    } else return false;
    return true;
}

#ifndef PRUSA
static void apply_orientation(Model& model, const configuration::json& transforms)
{
    if (auto orient = transforms.find("orient"); orient != transforms.end()) {
        const std::string value = configuration::scalar_text(*orient);
        if (value != "0" && value != "1") throw std::invalid_argument("Invalid orientation setting");
        if (value == "1") for (auto* object : model.objects) orientation::orient(object);
    }
}
#endif

#ifdef PRUSA
class ProfilePreset : public Preset {
public:
    ProfilePreset(Type type, const std::string& path)
        : Preset(type, std::filesystem::path(path).stem().string())
    {
        if (!path.empty()) config.load(path, ForwardCompatibilitySubstitutionRule::Disable);
    }
};

ProfileCompatibility check_prusa_profile_compatibility(const std::string& options_json,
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
    else check_profile_printer(print, active_printer, extra, "print_profile", result);
    if (printer_path.empty() || material_path.empty()) result.checked = false;
    else check_profile_printer(material, active_printer, extra, "material_profile", result);
    if (print_path.empty() || material_path.empty()) result.checked = false;
    else check_profile_process(material, active_process, active_printer, "material_profile",
                               "Material is incompatible with the selected print profile", result);
    return result;
}

std::string validate_prusa_configuration(const std::string& options_json,
                                         const std::vector<std::string>& profiles,
                                         const std::string& technology)
{
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration(technology, profiles, options_json);
    if (technology == "sla") return validate_sla_configuration(config);
    config.normalize_fdm();
    return config.validate();
}

static void with_prusa_plate(Model& model, const DynamicPrintConfig& config,
                             const boost::optional<Semver>& project_version, int plate_id,
                             const std::string& technology, const std::function<void()>& process)
{
    if (plate_id > MultipleBeds::get_max_beds()) throw PlateNotFoundError("Plate number exceeds PrusaSlicer limit");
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
        throw PlateNotFoundError("Requested plate is empty or missing");
    if (technology == "sla") MultipleBedsUtils::with_single_bed_model_sla(model, bed_index, process);
    else MultipleBedsUtils::with_single_bed_model_fff(model, bed_index, process);
}

std::vector<std::pair<std::string, size_t>> prusa_plate_objects(
    const std::string& file, const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& technology, int plate_id)
{
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
    if (plate_id <= 0 || !boost::algorithm::iends_with(file, ".3mf"))
        throw std::invalid_argument("Plate selection requires a 3MF project and a positive plate number");
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration(technology, profiles, options_json);
    boost::optional<Semver> project_version;
    DynamicPrintConfig project_config;
    ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Enable);
    Model model = FileReader::load_model_with_config(file, &project_config, &substitutions,
        project_version, FileReader::LoadAttribute::AddDefaultInstances);
    model.add_default_instances();
    std::vector<std::pair<std::string, size_t>> objects;
    with_prusa_plate(model, config, project_version, plate_id, technology, [&] {
        for (const auto* object : model.objects) {
            const size_t count = std::count_if(object->instances.begin(), object->instances.end(),
                [](const auto* instance) { return instance->printable; });
            if (count) objects.emplace_back(object->name, count);
        }
    });
    return objects;
}

bool fits_prusa_build_volume(const std::string& file, const std::string& options_json,
                             const std::vector<std::string>& profiles, const std::string& technology,
                             const std::string& transforms_json, int plate_id)
{
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
    if (plate_id < 0 || (plate_id > 0 && !boost::algorithm::iends_with(file, ".3mf")))
        throw std::invalid_argument("Plate selection requires a 3MF project");
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration(technology, profiles, options_json);
    const auto* bed = config.option<ConfigOptionPoints>("bed_shape");
    if (!bed || bed->values.empty()) throw std::invalid_argument("A build plate is required");
    BuildVolume volume(bed->values, config.opt_float("max_print_height"));
    if (!volume.valid()) throw std::invalid_argument("Invalid build plate shape");
    boost::optional<Semver> project_version;
    Model model;
    if (plate_id > 0) {
        DynamicPrintConfig project_config;
        ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Enable);
        model = FileReader::load_model_with_config(file, &project_config, &substitutions,
            project_version, FileReader::LoadAttribute::AddDefaultInstances);
    } else model = load({file});
    model.add_default_instances();
    bool fits = false;
    auto process = [&] {
        bool ensure_on_bed = true, arrange = false, dont_arrange = false;
        const auto transforms = configuration::json::parse(transforms_json);
        for (const auto& [key, item] : transforms.items()) {
            if (key == "center") continue;
            const std::string value = configuration::scalar_text(item);
            if (apply_geometry_transform(model, key, value)) continue;
            if (key == "ensure_on_bed") ensure_on_bed = value != "0";
            else if (key == "merge" || key == "arrange") arrange = value != "0";
            else if (key == "dont_arrange") dont_arrange = value != "0";
            else throw std::invalid_argument("Unsupported native transform: " + key);
        }
        if (arrange && !dont_arrange) throw std::invalid_argument("Build volume validation does not support arrangement");
        if (plate_id == 0 || transforms.contains("center"))
            center_model(model, transforms, volume.bed_center());
        if (ensure_on_bed) for (auto* object : model.objects) object->ensure_on_bed();
        fits = model_fits_build_volume(model, config) &&
            (technology != "sla" || model_fits_sla_display(model, config));
    };
    if (plate_id > 0) with_prusa_plate(model, config, project_version, plate_id, technology, process);
    else process();
    return fits;
}
#else
class OrcaProfilePreset : public Preset {
public:
    OrcaProfilePreset(Type type, const std::string& name, const std::string& path)
        : Preset(type, name)
    {
        ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Disable);
        std::map<std::string, std::string> values;
        std::string reason;
        if (config.load_from_json(path, substitutions, true, values, reason) != 0)
            throw std::invalid_argument("Invalid profile: " + reason);
    }
};

ProfileCompatibility check_orca_profile_compatibility(const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& printer_name,
    const std::string& print_name, const std::vector<std::string>& filament_names)
{
    if (profiles.size() != filament_names.size() + 2 || filament_names.empty())
        throw std::invalid_argument("Incomplete Orca profiles");
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration("fdm", profiles, options_json, filament_names.size());
    config.normalize_fdm();
    OrcaProfilePreset printer(Preset::TYPE_PRINTER, printer_name, profiles[0]);
    OrcaProfilePreset print(Preset::TYPE_PRINT, print_name, profiles[1]);
    OrcaProfilePreset active_print(Preset::TYPE_PRINT, print_name, profiles[1]);
    printer.is_system = true;
    printer.config = config;
    active_print.config = config;
    PresetWithVendorProfile active_printer(printer, nullptr), active_process(active_print, nullptr);
    DynamicPrintConfig extra;
    extra.set_key_value("printer_preset", new ConfigOptionString(printer.name));
    if (const auto* nozzles = printer.config.option<ConfigOptionFloats>("nozzle_diameter"))
        extra.set_key_value("num_extruders", new ConfigOptionInt(static_cast<int>(nozzles->values.size())));
    ProfileCompatibility result;
    check_profile_printer(print, active_printer, extra, "process", result);
    for (size_t i = 0; i < filament_names.size(); ++i) {
        OrcaProfilePreset filament(Preset::TYPE_FILAMENT, filament_names[i], profiles[i + 2]);
        const std::string setting = "filaments[" + std::to_string(i) + "]";
        check_profile_printer(filament, active_printer, extra, setting, result);
        check_profile_process(filament, active_process, active_printer, setting,
                              "Filament is incompatible with the selected process", result);
    }
    return result;
}

std::map<std::string, std::string> validate_orca_configuration(
    const std::string& options_json, const std::vector<std::string>& profiles, size_t filament_count)
{
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration("fdm", profiles, options_json, filament_count);
    config.normalize_fdm();
    auto errors = config.validate();
    if (auto error = manual_filament_map_error(config); !error.empty())
        errors.emplace("filament_map", std::move(error));
    errors.merge(orca_configuration_errors(config));
    return errors;
}

bool fits_orca_build_volume(const std::string& file, const std::string& options_json,
                            const std::vector<std::string>& profiles, size_t filament_count,
                            const std::string& transforms_json, int plate_id)
{
    if (plate_id < 0 || (plate_id > 0 && !boost::algorithm::iends_with(file, ".3mf")))
        throw std::invalid_argument("Plate selection requires a 3MF project");
    std::lock_guard<std::mutex> guard(mutex);
    auto config = load_configuration("fdm", profiles, options_json, filament_count);
    if (auto error = manual_filament_map_error(config); !error.empty())
        throw OrcaConfigurationError(error);
    if (auto errors = orca_configuration_errors(config); !errors.empty())
        throw OrcaConfigurationError(errors.begin()->first + ": " + errors.begin()->second);
    const auto* bed = config.option<ConfigOptionPoints>("printable_area");
    if (!bed || bed->values.empty()) throw std::invalid_argument("A build plate is required");
    const auto* areas = config.option<ConfigOptionPointsGroups>("extruder_printable_area");
    const auto* heights = config.option<ConfigOptionFloats>("extruder_printable_height");
    BuildVolume volume(bed->values, config.opt_float("printable_height"),
        areas ? areas->values : std::vector<std::vector<Vec2d>>{},
        heights ? heights->values : std::vector<double>{});
    if (!volume.valid()) throw std::invalid_argument("Invalid build plate shape");
    auto model = load({file}, plate_id);
    model.add_default_instances();
    const auto transforms = configuration::json::parse(transforms_json);
    apply_orientation(model, transforms);
    bool ensure_on_bed = true;
    for (const auto& [key, item] : transforms.items()) {
        if (key == "center") continue;
        const std::string value = configuration::scalar_text(item);
        if (key == "orient") continue;
        if (apply_geometry_transform(model, key, value)) continue;
        if (key == "ensure_on_bed") ensure_on_bed = value != "0";
        else if (key == "arrange" && value == "0") continue;
        else if (key == "arrange") throw std::invalid_argument("Build volume validation does not support arrangement");
        else throw std::invalid_argument("Unsupported native transform: " + key);
    }
    center_model(model, transforms, volume.bed_center());
    if (ensure_on_bed) for (auto* object : model.objects) object->ensure_on_bed();
    return model_fits_build_volume(model, config);
}
#endif

Result run(const std::vector<std::string>& files, const std::string& options_json,
           const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
           const std::string& output_path, const std::string& resources, int threads, bool release_memory, int plate_id,
           size_t filament_count, bool validate_only
#ifndef PRUSA
           , const std::vector<MaterialAssignment>& material_assignments
#endif
           )
{
    if (threads < 1) throw std::invalid_argument("threads must be positive");
    if (plate_id < 0 || (plate_id > 0 && (files.size() != 1 || !boost::algorithm::iends_with(files.front(), ".3mf"))))
        throw std::invalid_argument("Plate selection requires one 3MF project");
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
#ifndef PRUSA
    if (technology == "sla") throw std::invalid_argument("Orca does not support SLA");
#else
    if (filament_count) throw std::invalid_argument("Filament profiles are unsupported by this Prusa call");
#endif
    std::lock_guard<std::mutex> guard(mutex);
    const auto started = std::chrono::steady_clock::now();
    Result result;
    {
        ScopeGuard cleanup([release_memory] {
            if (!release_memory) return;
            scalable_allocation_command(TBBMALLOC_CLEAN_ALL_BUFFERS, nullptr);
#ifdef __GLIBC__
            malloc_trim(0);
#endif
        });
        tbb::task_arena arena(threads);
        arena.execute([&] {
            set_logging_level(0);
            if (!resources.empty()) set_resources_dir(resources);
            DynamicPrintConfig config = load_configuration(technology, profiles, options_json, filament_count);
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
#ifndef PRUSA
            if (auto error = manual_filament_map_error(config); !error.empty())
                throw OrcaConfigurationError(error);
            if (auto errors = orca_configuration_errors(config); !errors.empty())
                throw OrcaConfigurationError(errors.begin()->first + ": " + errors.begin()->second);
#endif
#ifdef PRUSA
            boost::optional<Semver> project_version;
            Model model;
            if (plate_id > 0) {
                DynamicPrintConfig project_config;
                ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Enable);
                model = FileReader::load_model_with_config(files.front(), &project_config, &substitutions,
                    project_version, FileReader::LoadAttribute::AddDefaultInstances);
            } else model = load(files);
#else
            Model model = load(files, plate_id);
            const auto* diameters = config.option<ConfigOptionFloats>("filament_diameter");
            std::set<std::pair<size_t, std::optional<size_t>>> assigned;
            std::string assignment_error;
            for (const auto& assignment : material_assignments) {
                if (!diameters || assignment.filament_slot == 0 || assignment.filament_slot > diameters->size())
                    assignment_error = "Material assignment refers to an unavailable filament slot";
                else if (assignment.object_index >= model.objects.size())
                    assignment_error = "Material assignment refers to an unavailable object";
                else if (assignment.part_index && *assignment.part_index >= model.objects[assignment.object_index]->volumes.size())
                    assignment_error = "Material assignment refers to an unavailable part";
                else if (!assigned.emplace(assignment.object_index, assignment.part_index).second)
                    assignment_error = "Duplicate material assignment";
                if (!assignment_error.empty()) break;
            }
            if (!assignment_error.empty()) {
                if (!validate_only) throw OrcaConfigurationError(assignment_error);
                result.validation_error = assignment_error;
                return;
            }
            for (const auto& assignment : material_assignments) {
                if (assignment.part_index) continue;
                auto* object = model.objects[assignment.object_index];
                object->config.set("extruder", int(assignment.filament_slot));
                for (auto* volume : object->volumes)
                    volume->config.set("extruder", int(assignment.filament_slot));
            }
            for (const auto& assignment : material_assignments) {
                if (assignment.part_index)
                    model.objects[assignment.object_index]->volumes[*assignment.part_index]->config.set(
                        "extruder", int(assignment.filament_slot));
            }
            for (const auto* object : model.objects) {
                for (const auto* volume : object->volumes)
                    for (int slot : volume->get_extruders())
                        if (diameters && slot > 0 && static_cast<size_t>(slot) > diameters->size())
                            assignment_error = "Model references unavailable filament slot " + std::to_string(slot);
                for (const auto& layer : object->layer_config_ranges) {
                    const auto* slot = layer.second.option("extruder");
                    if (diameters && slot && slot->getInt() > 0 &&
                        static_cast<size_t>(slot->getInt()) > diameters->size())
                        assignment_error = "Model references unavailable filament slot " + std::to_string(slot->getInt());
                }
            }
            if (!assignment_error.empty()) {
                if (!validate_only) throw OrcaConfigurationError(assignment_error);
                result.validation_error = assignment_error;
                return;
            }
#endif
            model.add_default_instances();
            auto process = [&] {
                const auto transforms = configuration::json::parse(transforms_json);
#ifndef PRUSA
                apply_orientation(model, transforms);
#endif
                bool arrange = false;
                bool dont_arrange = false;
                bool ensure_on_bed = true;
#ifndef PRUSA
                bool allow_rotations = false;
#endif
                for (const auto& [key, item] : transforms.items()) {
                    if (key == "center") continue;
                    const std::string value = configuration::scalar_text(item);
                    if (key == "orient") {
#ifdef PRUSA
                        throw std::invalid_argument("Prusa auto-orientation is unavailable");
#endif
                    } else if (key == "ensure_on_bed") ensure_on_bed = value != "0";
                    else if (key == "arrange" || key == "merge") arrange = value != "0";
                    else if (key == "dont_arrange") dont_arrange = value != "0";
#ifndef PRUSA
                    else if (key == "allow_rotations") allow_rotations = value != "0";
#endif
                    else if (!apply_geometry_transform(model, key, value))
                        throw std::invalid_argument("Unsupported native transform: " + key);
                }
#ifdef PRUSA
                if (plate_id > 0 && arrange && !dont_arrange)
                    throw PlateArrangementUnsupportedError("Selected plate arrangement is unavailable");
#endif
                const auto* bed = config.option<ConfigOptionPoints>(
#ifdef PRUSA
                    "bed_shape"
#else
                    "printable_area"
#endif
                );
                BoundingBoxf box;
                if (bed) for (const auto& point : bed->values) box.merge(point);
                if (arrange && !dont_arrange) {
#ifdef PRUSA
                    if (!bed || bed->values.empty()) throw PlacementError("A build plate is required for arrangement");
                    const auto previous_beds = s_multiple_beds;
                    ScopeGuard restore_beds([&] { s_multiple_beds = previous_beds; });
                    s_multiple_beds.update_build_volume(box);
                    arr2::ArrangeSettings params;
                    params.set_distance_from_objects(min_object_distance(config));
                    const auto arrange_bed = arr2::to_arrange_bed(get_bed_shape(config), s_multiple_beds.get_bed_gap());
                    arr2::Scene scene{arr2::SceneBuilder{}.set_bed(arrange_bed).set_arrange_settings(params).set_model(model)};
                    auto task = arr2::ArrangeTask<arr2::ArrangeItem>::create(scene);
                    auto arrangement_result = task->process_native(arr2::DummyCtl{});
                    // apply_on skips unarranged items and accepts virtual beds.
                    for (const auto& item : task->printable.selected)
                        if (arr2::get_bed_index(item) != 0) {
                            if (const auto id = arr2::retrieve_id(item))
                                for (const auto* object : model.objects)
                                    for (const auto* instance : object->instances)
                                        if (instance->id() == *id)
                                            throw PlacementError("Object " + object->name + " could not fit on the configured bed");
                            throw PlacementError("Objects could not fit on the configured bed");
                        }
                    if (!arrangement_result->apply_on(scene.model())) throw PlacementError("Objects could not fit on the configured bed");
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
                    auto exclusions = bed_exclusions(config);
                    if (!exclusions.empty()) params.do_final_align = false;
                    arrangement::arrange(polygons, exclusions, get_bed_shape(config), params);
                    const Polygon printable(get_bed_shape(config));
                    for (size_t index = 0; index < polygons.size(); ++index) {
                        const auto& polygon = polygons[index];
                        const auto& name = instances[index]->get_object()->name;
                        if (polygon.bed_idx != 0) throw PlacementError("Object " + name + " could not fit on the configured bed");
                        if (!diff_ex(polygon.transformed_poly(), printable).empty())
                            throw PlacementError("Object " + name + " could not fit on the configured bed");
                        for (const auto& exclusion : exclusions)
                            if (!intersection_ex(polygon.transformed_poly(), exclusion.poly).empty())
                                throw PlacementError("Object " + name + " overlaps an excluded area of the configured bed");
                    }
                    if (!apply_arrange_polys(polygons, instances, throw_if_out_of_bed))
                        throw PlacementError("Objects could not fit on the configured bed");
#endif
                }
#ifdef PRUSA
                const bool automatic_center = plate_id == 0 && (!arrange || dont_arrange);
#else
                const bool automatic_center = !arrange || dont_arrange;
#endif
                if (automatic_center || transforms.contains("center"))
                    center_model(model, transforms, box.defined ? box.center() : Vec2d(0, 0));
                if (ensure_on_bed)
                    for (auto* object : model.objects) object->ensure_on_bed();
                if ((validate_only || transforms.contains("center")) && !model_fits_build_volume(model, config)) {
                    if (validate_only) {
                        result.validation_error = "Model does not fit the configured build volume";
                        return;
                    }
                    throw PlacementError("Model does not fit the configured build volume");
                }
#ifdef PRUSA
                if (technology == "sla" && !model_fits_sla_display(model, config)) {
                    if (validate_only) {
                        result.validation_error = "Model does not fit the SLA display";
                        return;
                    }
                    throw PlacementError("Model does not fit the SLA display");
                }
#endif
#ifndef PRUSA
                if (arrange && !dont_arrange) {
                    const double height = config.opt_float("printable_height");
                    for (const auto* object : model.objects)
                        for (const auto* instance : object->instances) {
                            if (!instance->printable) continue;
                            const auto bounds = object->instance_bounding_box(*instance);
                            if (bounds.defined && bounds.max.z() > height + EPSILON)
                                throw PlacementError("Object " + object->name + " exceeds the configured build height");
                        }
                }
#endif
                if (!output_path.empty() && !std::filesystem::is_directory(std::filesystem::path(output_path).parent_path()))
                    throw std::invalid_argument("Output directory does not exist");
#ifdef PRUSA
                result.estimate = technology == "sla"
                    ? sla(model, config, result.output_path, validate_only ? &result : nullptr)
                    : fdm(model, config, result.output_path, validate_only ? &result : nullptr);
#else
                result.estimate = fdm(model, config, result.output_path, validate_only ? &result : nullptr);
#endif
                if (validate_only) return;
                if (result.estimate.material_ml <= 0 || !std::isfinite(result.estimate.estimated_print_time))
                    throw std::runtime_error("Invalid print statistics");
                if (result.estimate.material_g <= 0 || !std::isfinite(result.estimate.material_g))
                    throw std::invalid_argument("Material density must be positive; provide a material profile or density setting");
                auto snapshot = configuration::json::object();
                for (const auto& key : config.keys())
                    snapshot[key] = configuration::option_json(*config.def()->get(key), *config.option(key));
                result.settings_json = snapshot.dump();
            };
#ifdef PRUSA
            if (plate_id > 0) with_prusa_plate(model, config, project_version, plate_id, technology, process);
            else
#endif
                process();
        });
    }
    result.calculation_time = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
    return result;
}

static double model_volume(const Model& model, TriangleMesh& mesh)
{
    bool reflected = false;
    for (const auto* object : model.objects)
        for (const auto* volume : object->volumes)
            if (volume->is_model_part())
                for (const auto* instance : object->instances)
                    if (volume->get_matrix().linear().determinant() * instance->get_matrix().linear().determinant() < 0.)
                        reflected = true;
    if (!reflected) return mesh.volume();

    double total = 0.;
    for (const auto* object : model.objects)
        for (const auto* volume : object->volumes)
            if (volume->is_model_part()) {
                const auto& part = volume->mesh();
                const double raw_volume = part.stats().volume == -1.f ? its_volume(part.its) : part.stats().volume;
                const double volume_scale = std::abs(volume->get_matrix().linear().determinant());
                for (const auto* instance : object->instances)
                    total += raw_volume * volume_scale * std::abs(instance->get_matrix().linear().determinant());
            }
    return total;
}

static ModelInfo model_info(const Model& model)
{
    TriangleMesh mesh = model.mesh();
    const auto box = mesh.bounding_box();
    return {box.min.x(), box.min.y(), box.min.z(), box.max.x(), box.max.y(), box.max.z(),
            model_volume(model, mesh), mesh.facets_count(), mesh.stats().number_of_parts, mesh.stats().manifold()};
}

ModelInfo info(const std::string& file)
{
    std::lock_guard<std::mutex> guard(mutex);
    return model_info(load({file}));
}

#ifndef PRUSA
std::vector<PreviewObject> list_preview_objects(const std::string& file, int plate_id)
{
    if (plate_id < 0 || (plate_id > 0 && !boost::algorithm::iends_with(file, ".3mf")))
        throw std::invalid_argument("Plate selection requires a 3MF project");
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load({file}, plate_id);
    model.add_default_instances();
    std::vector<PreviewObject> objects;
    for (size_t index = 0; index < model.objects.size(); ++index) {
        const auto* object = model.objects[index];
        PreviewObject result{index, object->name, object->instances.size(), {}};
        for (size_t part = 0; part < object->volumes.size(); ++part) {
            const auto* volume = object->volumes[part];
            std::string role = "unknown";
            if (volume->is_model_part()) role = "model";
            else if (volume->is_negative_volume()) role = "negative";
            else if (volume->is_modifier()) role = "modifier";
            else if (volume->is_support_blocker()) role = "support_blocker";
            else if (volume->is_support_enforcer()) role = "support_enforcer";
            result.parts.push_back({part, volume->name, std::move(role)});
        }
        objects.push_back(std::move(result));
    }
    return objects;
}

std::string render_model_pixels(const std::string& file, int width, int height,
                                const std::string& view, const std::array<int, 4>& background, int plate_id,
                                std::optional<size_t> object_index, std::optional<size_t> instance_index)
{
    if (width < 32 || width > 4096 || height < 32 || height > 4096)
        throw std::invalid_argument("Invalid preview dimensions");
    if (view != "top" && view != "isometric") throw std::invalid_argument("Invalid preview view");
    if (plate_id < 0 || (plate_id > 0 && !boost::algorithm::iends_with(file, ".3mf")))
        throw std::invalid_argument("Plate selection requires a 3MF project");
    for (int channel : background)
        if (channel < 0 || channel > 255) throw std::invalid_argument("Invalid preview background");
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load({file}, plate_id);
    model.add_default_instances();
    if (instance_index && !object_index) throw std::invalid_argument("Instance selection requires an object");
    TriangleMesh mesh;
    if (object_index) {
        if (*object_index >= model.objects.size()) throw PreviewObjectNotFoundError("Preview object not found");
        const auto* object = model.objects[*object_index];
        if (instance_index) {
            if (*instance_index >= object->instances.size()) throw PreviewInstanceNotFoundError("Preview instance not found");
            mesh = object->raw_mesh();
            object->instances[*instance_index]->transform_mesh(&mesh);
        } else mesh = object->mesh();
    } else mesh = model.mesh();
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
        point.y() = height / 2.0 + (point.y() - center.y()) * scale;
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
    constexpr double barycentric_tolerance = 1e-12;
    const Vec3d light = view == "top" ? Vec3d(0, 0, 1) : Vec3d(1 / root3, 1 / root3, 1 / root3);
    for (const auto& face : mesh.its.indices) {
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
            if (w0 < -barycentric_tolerance || w1 < -barycentric_tolerance || w2 < -barycentric_tolerance) continue;
            const size_t i = size_t(y) * size_t(width) + size_t(x);
            const double z = w0 * a.z() + w1 * b.z() + w2 * c.z();
            if (z <= depth[i]) continue;
            depth[i] = z;
            pixels[i * 4] = char(shade);
            pixels[i * 4 + 1] = char(shade);
            pixels[i * 4 + 2] = char(shade);
            pixels[i * 4 + 3] = char(255);
        }
    }
    return pixels;
}

ModelInfo info_plate(const std::string& file, int plate_id)
{
    if (plate_id <= 0) throw std::invalid_argument("Plate number must be positive");
    if (!boost::algorithm::iends_with(file, ".3mf")) throw std::invalid_argument("Plate selection requires a 3MF project");
    std::lock_guard<std::mutex> guard(mutex);
    return model_info(load({file}, plate_id));
}

PreparedMesh prepare_mesh(const std::string& file, const std::string& output_path, bool auto_orient, double rotate_z)
{
    if ((!boost::algorithm::iends_with(file, ".stl") && !boost::algorithm::iends_with(file, ".step")
        && !boost::algorithm::iends_with(file, ".stp")) || !boost::algorithm::iends_with(output_path, ".stl"))
        throw std::invalid_argument("Mesh preparation requires an STL or STEP input and an STL output");
    if (!std::isfinite(rotate_z)) throw std::invalid_argument("Rotation must be finite");
    if (std::filesystem::exists(output_path) || std::filesystem::is_symlink(output_path))
        throw std::invalid_argument("Output already exists");
    std::lock_guard<std::mutex> guard(mutex);
    set_logging_level(0);
    Model model = load({file});
    model.add_default_instances();
    if (model.objects.size() != 1 || model.objects.front()->volumes.size() != 1 || model.objects.front()->instances.size() != 1)
        throw std::invalid_argument("Mesh preparation requires one object and one instance");
    auto* object = model.objects.front();
    auto* volume = object->volumes.front();
    auto* instance = object->instances.front();
    const Transform3d original = instance->get_matrix() * volume->get_matrix();
    if (auto_orient) orientation::orient(object);
    if (rotate_z != 0) object->rotate(rotate_z * (3.14159265358979323846 / 180.), Z);
    object->ensure_on_bed();
    model.center_instances_around_point(Vec2d(0, 0));
    const Transform3d transform = instance->get_matrix() * volume->get_matrix() * original.inverse();
    PreparedMesh result;
    result.info = model_info(model);
    for (size_t row = 0; row < 4; ++row)
        for (size_t column = 0; column < 4; ++column)
            result.transform[row][column] = transform.matrix()(row, column);
    TriangleMesh mesh = model.mesh();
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
}
