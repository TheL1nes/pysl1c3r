#include "libslic3r/PresetBundle.hpp"
#include "libslic3r/Utils.hpp"
#include <array>
#include <filesystem>
#include <stdexcept>
#include <tuple>

int main(int argc, char** argv)
{
    if (argc != 3) throw std::invalid_argument("Expected a manufacturer bundle and output directory");
    const std::filesystem::path source(argv[1]), output(argv[2]);
    Slic3r::set_resources_dir(source.parent_path().parent_path().string());
    Slic3r::PresetBundle bundle;
    bundle.load_configbundle(source.string(), Slic3r::PresetBundle::LoadConfigBundleAttribute::LoadSystem,
        Slic3r::ForwardCompatibilitySubstitutionRule::Disable);
    const std::array<std::tuple<Slic3r::PresetCollection*, const char*, const char*>, 3> profiles{{
        {&bundle.printers, "printer", "Prusa CORE One 0.4 nozzle"},
        {&bundle.prints, "print", "0.20mm SPEED @COREONE 0.4"},
        {&bundle.filaments, "filament", "Prusament PLA @COREONE"}}};
    for (const auto& [collection, directory, name] : profiles) {
        const auto* preset = collection->find_preset(name, false, false);
        if (!preset) throw std::runtime_error(std::string("Missing manufacturer preset: ") + name);
        auto config = preset->config;
        config.erase("inherits");
        std::filesystem::create_directories(output / directory);
        config.save((output / directory / (std::string(name) + ".ini")).string());
    }
}
