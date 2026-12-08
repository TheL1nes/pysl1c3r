#pragma once
#include "../api.hpp"
#include "libslic3r/Model.hpp"
#include "libslic3r/PrintConfig.hpp"
namespace slicer_engine {
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             ConfigurationValidation* validation = nullptr);
#ifdef PRUSA
std::string validate_sla_configuration(Slic3r::DynamicPrintConfig& config);
Estimate sla(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             ConfigurationValidation* validation = nullptr);
#else
void recenter_plate(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const Slic3r::BoundingBoxf& bed);
#endif
}
