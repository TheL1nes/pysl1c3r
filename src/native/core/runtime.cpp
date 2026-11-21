#include "print.hpp"
#include "configuration.hpp"
#include "libslic3r/Utils.hpp"
#ifdef PRUSA
#include "libslic3r/FileReader.hpp"
#include "libslic3r/Format/3mf.hpp"
#include "libslic3r/Format/SLAArchiveFormatRegistry.hpp"
#include "libslic3r/MultipleBeds.hpp"
#include <arrange-wrapper/ArrangeSettingsView.hpp>
#include <arrange-wrapper/ModelArrange.hpp>
#else
#include "libslic3r/Format/bbs_3mf.hpp"
#include "libslic3r/ModelArrange.hpp"
#include <boost/algorithm/string/predicate.hpp>
#endif
#include <tbb/task_arena.h>
#include <tbb/scalable_allocator.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <limits>
#include <cmath>
#include <filesystem>
#include <mutex>
#ifdef __GLIBC__
#include <malloc.h>
#endif

namespace slicer_engine {
using namespace Slic3r;
static std::mutex mutex;

#ifdef PRUSA
STLDiagnostics inspect_stl(const std::string& file)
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
    if (stl.facet_start.empty()) throw std::invalid_argument("STL contains no triangles");
    for (const auto& facet : stl.facet_start) {
        for (const auto& vertex : facet.vertex) {
            if (!vertex.allFinite()) throw std::invalid_argument("STL contains non-finite coordinates");
        }
    }
    stl_check_facets_exact(&stl);
    indexed_triangle_set mesh;
    stl_generate_shared_vertices(&stl, mesh);
    its_merge_vertices(mesh);
    std::vector<std::pair<std::pair<int, int>, bool>> edges;
    edges.reserve(mesh.indices.size() * 3);
    size_t degenerate_faces = stl.stats.degenerate_facets;
    for (const auto& face : mesh.indices) {
        const auto& a = mesh.vertices[face[0]];
        const auto& b = mesh.vertices[face[1]];
        const auto& c = mesh.vertices[face[2]];
        if ((b - a).cross(c - a).squaredNorm() == 0) ++degenerate_faces;
        for (int i = 0; i < 3; ++i) {
            const auto [first, second] = std::minmax(face[i], face[(i + 1) % 3]);
            edges.emplace_back(std::make_pair(first, second), face[i] < face[(i + 1) % 3]);
        }
    }
    std::sort(edges.begin(), edges.end());
    size_t open_edges = 0, non_manifold_edges = 0, inconsistent_winding_edges = 0;
    for (auto first = edges.begin(); first != edges.end();) {
        auto last = first + 1;
        while (last != edges.end() && last->first == first->first) ++last;
        const auto count = last - first;
        if (count == 1) ++open_edges;
        else if (count == 2 && first->second == (first + 1)->second) ++inconsistent_winding_edges;
        else if (count > 2) ++non_manifold_edges;
        first = last;
    }
    std::optional<bool> disconnected;
    if (!non_manifold_edges) disconnected = its_is_splittable(mesh);
    std::optional<bool> outward_orientation;
    if (!mesh.indices.empty() && !open_edges && !non_manifold_edges &&
        !inconsistent_winding_edges && !degenerate_faces && disconnected == false) {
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
    return {open_edges, non_manifold_edges, inconsistent_winding_edges, degenerate_faces, disconnected, outward_orientation};
}

#endif

static Model load(const std::vector<std::string>& files)
{
    if (files.empty()) throw std::invalid_argument("At least one model is required");
#ifndef PRUSA
    set_temporary_dir(std::filesystem::temp_directory_path().string());
#endif
    Model model;
    for (const auto& file : files) {
        if (!std::filesystem::is_regular_file(file)) throw std::invalid_argument("Model does not exist: " + file);
#ifdef PRUSA
        Model part = FileReader::load_model(file);
#else
        constexpr double step_linear_deflection_mm = 0.003;
        constexpr double step_angular_deflection_rad = 0.5;
        const auto strategy = LoadStrategy::AddDefaultInstances | LoadStrategy::LoadModel;
        Model part = boost::algorithm::iends_with(file, ".step") || boost::algorithm::iends_with(file, ".stp")
            ? Model::read_from_step(file, strategy, nullptr, nullptr, nullptr,
                step_linear_deflection_mm, step_angular_deflection_rad, false)
            : Model::read_from_file(file, nullptr, nullptr, strategy);
#endif
        for (const auto* object : part.objects) model.add_object(*object);
    }
    if (model.objects.empty()) throw std::invalid_argument("Empty model");
    return model;
}

Result run(const std::vector<std::string>& files, const std::string& options_json,
           const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
           const std::string& output_path, const std::string& resources, int threads, bool release_memory)
{
    if (threads < 1) throw std::invalid_argument("threads must be positive");
    if (technology != "fdm" && technology != "sla") throw std::invalid_argument("Unsupported technology");
#ifndef PRUSA
    if (technology == "sla") throw std::invalid_argument("Orca does not support SLA");
#endif
    std::lock_guard<std::mutex> guard(mutex);
    const auto started = std::chrono::steady_clock::now();
    Result result;
    {
        tbb::task_arena arena(threads);
        arena.execute([&] {
            set_logging_level(0);
            if (!resources.empty()) set_resources_dir(resources);
            DynamicPrintConfig config;
#ifdef PRUSA
            if (technology == "sla") config.apply(SLAFullPrintConfig(), true);
            else
#endif
                config.apply(FullPrintConfig(), true);
            for (const auto& profile : profiles) {
                if (!std::filesystem::is_regular_file(profile)) throw std::invalid_argument("Profile does not exist: " + profile);
#ifdef PRUSA
                config.load(profile, ForwardCompatibilitySubstitutionRule::Disable);
#else
                ConfigSubstitutionContext substitutions(ForwardCompatibilitySubstitutionRule::Disable);
                std::map<std::string, std::string> values;
                std::string reason;
                if (config.load_from_json(profile, substitutions, true, values, reason) != 0)
                    throw std::invalid_argument("Invalid profile: " + reason);
#endif
            }
            configuration::apply_json(config, options_json);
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
            Model model = load(files);
            model.add_default_instances();
            const auto transforms = configuration::json::parse(transforms_json);
            bool arrange = false;
            bool dont_arrange = false;
            bool ensure_on_bed = true;
            for (const auto& [key, item] : transforms.items()) {
                const std::string value = configuration::scalar_text(item);
                if (key == "scale") {
                    const double factor = std::stod(value);
                    if (!std::isfinite(factor) || factor <= 0) throw std::invalid_argument("Invalid scale");
                    for (auto* object : model.objects) object->scale(factor);
                } else if (key == "rotate" || key == "rotate_x" || key == "rotate_y") {
                    const double radians = std::stod(value) * 3.14159265358979323846 / 180.;
                    if (!std::isfinite(radians)) throw std::invalid_argument("Invalid rotation");
                    for (auto* object : model.objects) object->rotate(radians, key == "rotate_x" ? X : key == "rotate_y" ? Y : Z);
                } else if (key == "ensure_on_bed") ensure_on_bed = value != "0";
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
            if (arrange && !dont_arrange) {
#ifdef PRUSA
                arr2::ArrangeSettings params;
                params.set_distance_from_objects(min_object_distance(config));
                const auto bed = arr2::to_arrange_bed(get_bed_shape(config), s_multiple_beds.get_bed_gap());
                if (!arrange_objects(model, bed, params))
                    throw std::runtime_error("Objects could not fit on the configured bed");
#else
                ArrangeParams params(scaled(min_object_distance(config)));
                params.progressind = [](unsigned, std::string) {};
                ModelInstancePtrs instances;
                auto polygons = get_arrange_polys(model, instances);
                // Orca treats -1 as unfit; candidates must start on physical bed 0.
                for (auto& polygon : polygons) polygon.bed_idx = 0;
                arrangement::update_selected_items_inflation(polygons, &config, params);
                arrangement::arrange(polygons, get_bed_shape(config), params);
                if (!apply_arrange_polys(polygons, instances, throw_if_out_of_bed))
                    throw std::runtime_error("Objects could not fit on the configured bed");
#endif
            } else model.center_instances_around_point(box.defined ? box.center() : Vec2d(0, 0));
            if (ensure_on_bed)
                for (auto* object : model.objects) object->ensure_on_bed();
            if (!output_path.empty() && !std::filesystem::is_directory(std::filesystem::path(output_path).parent_path()))
                throw std::invalid_argument("Output directory does not exist");
#ifdef PRUSA
            result.estimate = technology == "sla" ? sla(model, config, result.output_path) : fdm(model, config, result.output_path);
#else
            result.estimate = fdm(model, config, result.output_path);
#endif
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

ModelInfo info(const std::string& file)
{
    std::lock_guard<std::mutex> guard(mutex);
    Model model = load({file});
    TriangleMesh mesh = model.mesh();
    const auto box = mesh.bounding_box();
    return {box.min.x(), box.min.y(), box.min.z(), box.max.x(), box.max.y(), box.max.z(),
            mesh.volume(), mesh.facets_count(), mesh.stats().number_of_parts, mesh.stats().manifold()};
}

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
