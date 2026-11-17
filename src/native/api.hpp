#pragma once
#include <array>
#include <map>
#include <optional>
#include <string>
#include <stdexcept>
#include <vector>

namespace slicer_engine {
#ifndef PRUSA
std::string resolve_orca_preset(const std::string& file, const std::string& type);
std::string resolve_orca_bed_type(const std::string& printer_model, const std::string& model_id,
                                   const std::string& default_bed_type);
#endif
struct PlacementError : std::runtime_error { using std::runtime_error::runtime_error; };
struct PlateNotFoundError : std::runtime_error { using std::runtime_error::runtime_error; };
struct PlateArrangementUnsupportedError : std::runtime_error { using std::runtime_error::runtime_error; };
struct GCodeTemplateError : std::runtime_error { using std::runtime_error::runtime_error; };
struct SlicingObjectsError : std::runtime_error { using std::runtime_error::runtime_error; };
struct OrcaConfigurationError : std::runtime_error { using std::runtime_error::runtime_error; };
struct PreviewObjectNotFoundError : std::runtime_error { using std::runtime_error::runtime_error; };
struct PreviewInstanceNotFoundError : std::runtime_error { using std::runtime_error::runtime_error; };
struct FilamentUsage {
    size_t extruder;
    double material_g, material_ml;
    double model_material_g, model_material_ml;
    double support_material_g, support_material_ml;
    double flush_material_g, flush_material_ml;
    double wipe_tower_material_g, wipe_tower_material_ml;
};
struct Estimate {
    double material_g = 0, material_ml = 0, estimated_print_time = 0;
    double model_material_g = 0, model_material_ml = 0;
    double support_material_g = 0, support_material_ml = 0;
    std::vector<FilamentUsage> filaments;
};
struct Result {
    Estimate estimate;
    std::string output_path;
    std::string settings_json;
    std::string validation_error;
    bool model_checked = false;
    double calculation_time = 0;
};
struct ModelInfo {
    double min_x, min_y, min_z, max_x, max_y, max_z, volume;
    size_t number_of_facets;
    int number_of_parts;
    bool manifold;
};
struct PreparedMesh {
    ModelInfo info;
    std::array<std::array<double, 4>, 4> transform;
};
struct PreviewPart {
    size_t part_index;
    std::string name;
    std::string role;
};
struct PreviewObject {
    size_t object_index;
    std::string name;
    size_t instance_count;
    std::vector<PreviewPart> parts;
};
struct MaterialAssignment {
    size_t object_index;
    std::optional<size_t> part_index;
    size_t filament_slot;
};
struct GCodeMove {
    unsigned int layer;
    unsigned int tool;
    bool extrusion;
    std::array<float, 3> start;
    std::array<float, 3> end;
};
struct STLDiagnostics {
    size_t open_edges;
    size_t non_manifold_edges;
    std::optional<bool> non_manifold_vertices;
    size_t inconsistent_winding_edges;
    size_t degenerate_faces;
    std::optional<bool> disconnected;
    std::optional<bool> outward_orientation;
    std::optional<bool> self_intersections;
};
struct ModelPartDiagnostics {
    size_t object_index;
    std::string object_name;
    size_t part_index;
    std::string part_name;
    STLDiagnostics geometry;
};
struct ModelGeometryDiagnostics {
    std::vector<ModelPartDiagnostics> parts;
    std::optional<bool> placed_surface_intersections;
};
struct STLRepairStats {
    int edges_fixed, degenerate_facets, facets_removed, facets_reversed, backwards_edges;
};
struct ProfileCompatibility {
    std::vector<std::pair<std::string, std::string>> errors;
    bool checked = true;
};
Result run(const std::vector<std::string>& files, const std::string& options_json,
           const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
           const std::string& output_path, const std::string& resources, int threads, bool release_memory, int plate_id,
           size_t filament_count, bool validate_only
#ifndef PRUSA
           , const std::vector<MaterialAssignment>& material_assignments
#endif
           );
ModelInfo info(const std::string& file);
ModelInfo info_plate(const std::string& file, int plate_id);
PreparedMesh prepare_mesh(const std::string& file, const std::string& output_path, bool auto_orient, double rotate_z);
std::string render_model_pixels(const std::string& file, int width, int height,
                                const std::string& view, const std::array<int, 4>& background, int plate_id,
                                std::optional<size_t> object_index, std::optional<size_t> instance_index);
std::vector<PreviewObject> list_preview_objects(const std::string& file, int plate_id);
void export_project(const std::vector<std::string>& files, const std::string& output_path);
std::vector<GCodeMove> read_gcode_moves(const std::string& file, std::optional<unsigned int> layer);
STLDiagnostics inspect_stl(const std::string& file, bool check_self_intersections);
ModelGeometryDiagnostics inspect_model_geometry(const std::string& file, bool check_self_intersections, bool check_placed_surfaces);
STLRepairStats repair_stl(const std::string& file, const std::string& output);
std::vector<std::pair<std::string, size_t>> prusa_plate_objects(
    const std::string& file, const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& technology, int plate_id);
std::string validate_prusa_configuration(const std::string& options_json,
                                         const std::vector<std::string>& profiles,
                                         const std::string& technology);
ProfileCompatibility check_prusa_profile_compatibility(const std::string& options_json,
    const std::string& printer, const std::string& print, const std::string& material,
    const std::string& technology);
std::map<std::string, std::string> validate_orca_configuration(
    const std::string& options_json, const std::vector<std::string>& profiles, size_t filament_count);
ProfileCompatibility check_orca_profile_compatibility(const std::string& options_json,
    const std::vector<std::string>& profiles, const std::string& printer_name,
    const std::string& print_name, const std::vector<std::string>& filament_names);
bool fits_prusa_build_volume(const std::string& file, const std::string& options_json,
                             const std::vector<std::string>& profiles, const std::string& technology,
                             const std::string& transforms_json, int plate_id);
bool fits_orca_build_volume(const std::string& file, const std::string& options_json,
                            const std::vector<std::string>& profiles, size_t filament_count,
                            const std::string& transforms_json, int plate_id);
}
