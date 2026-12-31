#pragma once
#include "../api.hpp"
#include "libslic3r/Model.hpp"
#include "libslic3r/PrintConfig.hpp"
#ifndef PRUSA
namespace Slic3r { struct PlateData; }
#endif
namespace slicer_engine {
Estimate fdm(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             ConfigurationValidation* validation = nullptr);
#ifdef PRUSA
std::string validate_sla_configuration(Slic3r::DynamicPrintConfig& config);
Estimate sla(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const std::string& output,
             ConfigurationValidation* validation = nullptr);
#else
void export_sliced_plate(Slic3r::Model&, Slic3r::DynamicPrintConfig&, Slic3r::PlateData&, const std::string&);
void recenter_plate(Slic3r::Model& model, Slic3r::DynamicPrintConfig& config, const Slic3r::BoundingBoxf& bed);
#endif
}
