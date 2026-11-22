#include "geometry.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cctype>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <limits>

namespace slicer_engine {
using namespace Slic3r;

GeometryDiagnostics inspect_geometry(const std::string& file)
{
    std::string extension = std::filesystem::path(file).extension().string();
    std::transform(extension.begin(), extension.end(), extension.begin(), [](unsigned char c) { return std::tolower(c); });
    indexed_triangle_set mesh;
    size_t degenerate_faces = 0;
    if (extension == ".stl") {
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
        const bool all_degenerate = std::all_of(stl.facet_start.begin(), stl.facet_start.end(), [](const auto& facet) {
            return facet.vertex[0] == facet.vertex[1] || facet.vertex[1] == facet.vertex[2] || facet.vertex[0] == facet.vertex[2];
        });
        if (all_degenerate)
            return {0, 0, std::nullopt, 0, stl.facet_start.size(), std::nullopt, std::nullopt};
        stl_check_facets_exact(&stl);
        stl_generate_shared_vertices(&stl, mesh);
        degenerate_faces = stl.stats.degenerate_facets;
    } else {
        mesh = load_geometry(file);
        if (mesh.indices.empty()) throw std::invalid_argument("Model contains no triangles");
        for (const auto& vertex : mesh.vertices)
            if (!vertex.allFinite()) throw std::invalid_argument("Model contains non-finite coordinates");
    }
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
    std::optional<bool> outward_orientation;
    if (!mesh.indices.empty() && !open_edges && !non_manifold_edges &&
        non_manifold_vertices == false && !inconsistent_winding_edges && disconnected == false) {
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
    return {open_edges, non_manifold_edges, non_manifold_vertices, inconsistent_winding_edges, degenerate_faces, disconnected, outward_orientation};
}
}
