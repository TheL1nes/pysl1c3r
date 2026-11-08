#pragma once
#include "../api.hpp"
#include "libslic3r/Model.hpp"
#include "libslic3r/PrintConfig.hpp"
namespace slicer_engine {
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output);
#ifdef PRUSA
Estimate sla(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output);
#endif
}
