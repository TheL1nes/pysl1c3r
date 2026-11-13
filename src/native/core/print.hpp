#pragma once
#include "../api.hpp"
#include "libslic3r/Model.hpp"
#include "libslic3r/PrintConfig.hpp"
namespace slicer_engine {
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             Result* validation_result = nullptr);
#ifdef PRUSA
Estimate sla(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             Result* validation_result = nullptr);
std::string validate_sla_configuration(Slic3r::DynamicPrintConfig& config);
#endif
}
