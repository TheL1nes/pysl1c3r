#pragma once
#include <array>
#include <map>
#include <optional>
#include <string>
#include <stdexcept>
#include <utility>
#include <vector>

namespace slicer_engine {
#ifdef PRUSA
struct GCodePreview {
    std::vector<std::string> images;
    std::map<unsigned int, std::map<std::string, double>> lengths;
    std::map<std::string, std::array<unsigned char, 3>> legend;
};
GCodePreview render_gcode_layer(const std::string& file, const std::vector<unsigned int>& layers, int width, int height, const std::string& palette, const std::string& view, const std::vector<std::string>& roles, bool travel, bool overlay);
#endif
struct PlacementError : std::runtime_error { using std::runtime_error::runtime_error; };
#ifndef PRUSA
struct OrcaWarning {
    int level;
    std::string message, code;
};
struct FilamentUsage {
    size_t filament_slot;
    double material_g, material_ml, model_material_g, model_material_ml, support_material_g, support_material_ml;
};
#endif
struct Estimate {
    double material_g = 0, material_ml = 0, estimated_print_time = 0;
    double model_material_g = 0, model_material_ml = 0;
    double support_material_g = 0, support_material_ml = 0;
#ifndef PRUSA
    std::vector<FilamentUsage> filaments;
    std::vector<OrcaWarning> warnings;
#endif
};
struct Result {
    Estimate estimate;
    std::string output_path;
    std::string settings_json;
    double calculation_time = 0;
};
struct ConfigurationValidation {
    bool fits = false;
    bool model_checked = false;
    bool print_checked = false;
    std::string error;
};
struct ProfileCompatibility {
    bool checked = true;
    std::vector<std::string> errors;
};
struct ModelInfo {
    double min_x, min_y, min_z, max_x, max_y, max_z, volume;
    size_t number_of_facets;
    int number_of_parts;
    bool manifold;
};
struct GeometryDiagnostics {
    size_t open_edges, non_manifold_edges;
    std::optional<bool> non_manifold_vertices;
    size_t inconsistent_winding_edges, degenerate_faces;
    std::optional<bool> disconnected, outward_orientation;
};
GeometryDiagnostics inspect_geometry(const std::string& file);

struct STLRepairStats {
    std::optional<int> edges_fixed, degenerate_facets, facets_removed, facets_reversed, backwards_edges;
};
STLRepairStats repair_stl(const std::string& file, const std::string& output);

#ifndef PRUSA
struct MaterialAssignment {
    size_t object_index;
    std::optional<size_t> part_index;
    size_t filament_slot;
};
#endif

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
           );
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
    );
#ifdef PRUSA
ProfileCompatibility check_profile_compatibility(const std::string& options_json,
    const std::string& printer_path, const std::string& print_path, const std::string& material_path,
    const std::string& technology);
#else
ProfileCompatibility check_profile_compatibility(const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& printer_name,
    const std::string& print_name, const std::vector<std::string>& filament_names);
#endif
ModelInfo info(const std::string& file);
#ifndef PRUSA
std::string render_model_png(const std::string& file, int width, int height,
                             const std::string& view, const std::array<int, 4>& background,
                             const std::array<int, 3>& model_color, bool material_colors = false,
                             const std::vector<std::string>& material_palette = {}, bool prusa_project = false);
struct PreparedMesh {
    ModelInfo info;
    std::array<std::array<double, 4>, 4> transform;
};
PreparedMesh prepare_mesh(const std::string& file, const std::string& output_path,
                          const std::vector<std::pair<std::string, std::optional<double>>>& operations);
#endif
void export_project(const std::vector<std::string>& files, const std::string& output_path);
void create_project(const std::string& project_json, const std::string& output_path);
}
