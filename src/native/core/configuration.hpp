#pragma once
#include "libslic3r/PrintConfig.hpp"
#include <nlohmann/json.hpp>

namespace slicer_engine::configuration {
using namespace Slic3r;
using json = nlohmann::json;

inline const t_config_enum_values &enum_values(const ConfigOptionDef &definition) {
#if defined(PRUSA) || defined(SCHEMA_PRUSA)
    std::unique_ptr<ConfigOption> option(definition.create_empty_option());
    const auto *mapping = definition.type == coEnum
        ? static_cast<const ConfigOptionEnumGeneric*>(option.get())->keys_map
        : static_cast<const ConfigOptionEnumsGeneric*>(option.get())->keys_map;
#else
    const auto *mapping = definition.enum_keys_map;
#endif
    if (!mapping) throw std::runtime_error("Enum definition has no native mapping");
    return *mapping;
}

inline json enum_value(const ConfigOptionDef &definition, int value) {
    for (const auto &[name, code] : enum_values(definition))
        if (code == value) return name;
    throw std::runtime_error("Enum default has no native name");
}

inline json option_json(const ConfigOptionDef &definition, const ConfigOption &value) {
    if (value.is_scalar() && value.nullable() && value.is_nil()) return nullptr;
    if (value.is_scalar()) {
        switch (value.type()) {
        case coFloat: case coPercent: return value.getFloat();
        case coInt: return value.getInt();
        case coBool: return value.getBool();
        case coString: return static_cast<const ConfigOptionString&>(value).value;
        case coEnum: return value.serialize();
        case coFloatOrPercent: {
            const auto &number = static_cast<const ConfigOptionFloatOrPercent&>(value);
            return number.percent ? json(number.serialize()) : json(number.value);
        }
        case coPoint: {
            const auto &point = static_cast<const ConfigOptionPoint&>(value).value;
            return json::array({point.x(), point.y()});
        }
        case coPoint3: {
            const auto &point = static_cast<const ConfigOptionPoint3&>(value).value;
            return json::array({point.x(), point.y(), point.z()});
        }
        default: throw std::runtime_error("Unsupported scalar default");
        }
    }
    const auto &vector = static_cast<const ConfigOptionVectorBase&>(value);
    json result = json::array();
    for (size_t index = 0; index < vector.size(); ++index) {
        if (value.nullable() && vector.is_nil(index)) {
            result.push_back(nullptr);
            continue;
        }
        switch (value.type()) {
        case coFloats: case coPercents:
            result.push_back(static_cast<const ConfigOptionVector<double>&>(value).values[index]); break;
        case coInts:
            result.push_back(static_cast<const ConfigOptionVector<int>&>(value).values[index]); break;
        case coEnums: {
#if defined(PRUSA) || defined(SCHEMA_PRUSA)
            const int code = value.getInts()[index];
#else
            const int code = static_cast<const ConfigOptionVector<int>&>(value).values[index];
#endif
            result.push_back(enum_value(definition, code)); break;
        }
        case coStrings:
            result.push_back(static_cast<const ConfigOptionVector<std::string>&>(value).values[index]); break;
        case coBools:
            result.push_back(bool(static_cast<const ConfigOptionVector<unsigned char>&>(value).values[index])); break;
        case coPoints: {
            const auto &point = static_cast<const ConfigOptionVector<Vec2d>&>(value).values[index];
            result.push_back(json::array({point.x(), point.y()})); break;
        }
#if !defined(PRUSA) && !defined(SCHEMA_PRUSA)
        case coPointsGroups: {
            json points = json::array();
            for (const auto &point : static_cast<const ConfigOptionPointsGroups&>(value).values[index])
                points.push_back(json::array({point.x(), point.y()}));
            result.push_back(std::move(points)); break;
        }
#endif
        case coFloatsOrPercents: {
            const auto &number = static_cast<const ConfigOptionVector<FloatOrPercent>&>(value).values[index];
            result.push_back(number.percent ? json(vector.vserialize()[index]) : json(number.value)); break;
        }
        default: throw std::runtime_error("Unsupported vector default");
        }
    }
    return result;
}

}

namespace slicer_engine::configuration {
inline std::string scalar_text(const json& value)
{
    if (value.is_null()) return "nil";
    if (value.is_boolean()) return value.get<bool>() ? "1" : "0";
    return value.is_string() ? value.get<std::string>() : value.dump();
}

inline void apply_json(Slic3r::DynamicPrintConfig& config, const std::string& input)
{
    const json values = json::parse(input);
    if (!values.is_object()) throw std::invalid_argument("Print settings must be an object");
    for (const auto& [key, value] : values.items()) {
        const auto* definition = config.def()->get(key);
        if (!definition) {
#if !defined(PRUSA) && !defined(SCHEMA_PRUSA)
            if (!value.is_array() && !value.is_object() && !value.is_null()) {
                std::string legacy_key = key;
                std::string legacy_value = scalar_text(value);
                Slic3r::PrintConfigDef::handle_legacy(legacy_key, legacy_value);
                const auto* converted = legacy_key.empty() ? nullptr : config.def()->get(legacy_key);
                if (legacy_key != key && converted) {
                    if (converted->type == Slic3r::coString)
                        legacy_value = Slic3r::escape_string_cstyle(legacy_value);
                    config.set_deserialize_strict(legacy_key, legacy_value);
                    continue;
                }
            }
#endif
            throw std::invalid_argument("Unknown print setting: " + key);
        }
        std::string text;
        if (definition->type == Slic3r::coString) {
            text = Slic3r::escape_string_cstyle(value.get<std::string>());
        } else if (definition->type == Slic3r::coStrings && value.is_array()) {
            text = Slic3r::escape_strings_cstyle(value.get<std::vector<std::string>>());
#if !defined(PRUSA) && !defined(SCHEMA_PRUSA)
        } else if (definition->type == Slic3r::coPointsGroups) {
            if (!value.is_array())
                throw std::invalid_argument("Point groups must be an array");
            Slic3r::ConfigOptionPointsGroups groups;
            for (const auto& group : value) {
                if (!group.is_array())
                    throw std::invalid_argument("Point group must be an array");
                Slic3r::Vec2ds points;
                for (const auto& point : group) {
                    if (!point.is_array() || point.size() != 2)
                        throw std::invalid_argument("Point must contain two coordinates");
                    points.emplace_back(point[0].get<double>(), point[1].get<double>());
                }
                groups.values.push_back(std::move(points));
            }
            config.set_key_value(key, groups.clone());
            continue;
#endif
        } else if (value.is_array()) {
            for (const auto& item : value) {
                if (!text.empty()) text += ',';
                if (item.is_array()) {
                    bool first = true;
                    for (const auto& coordinate : item) {
                        if (!first) text += 'x';
                        first = false;
                        text += scalar_text(coordinate);
                    }
                } else {
                    text += scalar_text(item);
                    if (definition->type == Slic3r::coPercents && item.is_number()) text += '%';
                }
            }
        } else {
            text = scalar_text(value);
            if (definition->type == Slic3r::coPercent && value.is_number()) text += '%';
        }
        config.set_deserialize_strict(key, text);
    }
}
}
