#include "libslic3r/PresetBundle.hpp"
#include <nlohmann/json.hpp>
#include <exception>
#include <iostream>
#include <map>
#include <sstream>
#include <string>

int main(int argc, char **argv) try {
    if (argc == 2 && std::string(argv[1]) == "--version") {
        std::cout << ORCA_SOURCE_REVISION << '\n';
        return 0;
    }
    if (argc != 1) {
        std::cerr << "Usage: orca_profile_resolver [--version]\n";
        return 1;
    }
    Slic3r::PresetBundle bundle;
    std::string line;
    while (std::getline(std::cin, line)) {
        auto input = nlohmann::json::parse(line);
        auto kind = input.at("kind").get<std::string>();
        auto path = input.at("path").get<std::string>();
        if (kind != "machine" && kind != "process" && kind != "filament") {
            std::cerr << "Unknown profile type: " << kind << '\n';
            return 1;
        }
        auto type = kind == "machine" ? Slic3r::Preset::TYPE_PRINTER :
            kind == "process" ? Slic3r::Preset::TYPE_PRINT : Slic3r::Preset::TYPE_FILAMENT;
        Slic3r::DynamicPrintConfig config;
        Slic3r::ConfigSubstitutionContext substitutions(Slic3r::ForwardCompatibilitySubstitutionRule::Disable);
        std::map<std::string, std::string> metadata;
        std::string error;
        if (config.load_from_json(path, substitutions, true, metadata, error) != 0 ||
            !bundle.resolve_preset_config(config, type, path, Slic3r::ForwardCompatibilitySubstitutionRule::Disable, error, true)) {
            std::cerr << path << ": " << error << '\n';
            return 1;
        }
        std::ostringstream result;
        config.save_to_json(result, metadata["name"], "system", "");
        std::cout << nlohmann::json::parse(result.str()).dump() << std::endl;
    }
} catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
}
