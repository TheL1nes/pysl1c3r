#pragma once
#include "../api.hpp"
#include "libslic3r/TriangleMesh.hpp"

namespace slicer_engine {
indexed_triangle_set load_geometry(const std::string& file);
}
