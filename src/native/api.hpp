#pragma once
#include <optional>
#include <string>
#include <vector>

namespace slicer_engine {
struct Estimate {
    double material_g = 0, material_ml = 0, estimated_print_time = 0;
    double model_material_g = 0, model_material_ml = 0;
    double support_material_g = 0, support_material_ml = 0;
};
struct Result {
    Estimate estimate;
    std::string output_path;
    std::string settings_json;
    double calculation_time = 0;
};
struct ModelInfo {
    double min_x, min_y, min_z, max_x, max_y, max_z, volume;
    size_t number_of_facets;
    int number_of_parts;
    bool manifold;
};
#ifdef PRUSA
struct STLDiagnostics {
    size_t open_edges, non_manifold_edges;
    std::optional<bool> non_manifold_vertices;
    size_t inconsistent_winding_edges, degenerate_faces;
    std::optional<bool> disconnected, outward_orientation;
};
STLDiagnostics inspect_stl(const std::string& file);
#endif

Result run(const std::vector<std::string>& files, const std::string& options_json,
           const std::vector<std::string>& profiles, const std::string& transforms_json, const std::string& technology,
           const std::string& output_path, const std::string& resources, int threads, bool release_memory);
ModelInfo info(const std::string& file);
void export_project(const std::vector<std::string>& files, const std::string& output_path);
}
