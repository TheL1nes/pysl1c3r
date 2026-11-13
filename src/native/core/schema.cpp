#include "configuration.hpp"
#include <cfloat>
#include <iostream>
#include <limits>

using namespace Slic3r;
using slicer_engine::configuration::enum_values;
using slicer_engine::configuration::option_json;
using json = nlohmann::json;

static std::string kind(ConfigOptionType type) {
    switch (int(type) & ~coVectorType) {
    case coFloat: return "float";
    case coInt: return "int";
    case coString: return "str";
    case coPercent: return "percent";
    case coFloatOrPercent: return "float_or_percent";
    case coPoint: return "point2";
    case coPoint3: return "point3";
    case coBool: return "bool";
    case coEnum: return "enum";
#if !defined(PRUSA) && !defined(SCHEMA_PRUSA)
    case int(coPointsGroups) & ~coVectorType: return "point2_group";
    case int(coIntsGroups) & ~coVectorType: return "int_group";
#endif
    default: throw std::runtime_error("Unsupported ConfigOptionType");
    }
}

int main() {
    json result = json::object();
    for (const auto &[name, option] : print_config_def.options) {
        json field = {
            {"kind", kind(option.type)},
            {"vector", bool(int(option.type) & coVectorType)},
            {"nullable", option.default_value && option.default_value->nullable()},
            {"has_default", bool(option.default_value)},
            {"description", option.tooltip}
        };
        if (option.default_value) {
            field["default"] = option_json(option, *option.default_value);
            field["default_kind"] = kind(option.default_value->type());
            field["default_vector"] = !option.default_value->is_scalar();
        }
        if (option.min > -FLT_MAX) field["minimum"] = option.min;
        if (option.max < FLT_MAX) field["maximum"] = option.max;
        if ((int(option.type) & ~coVectorType) == coInt) {
            field["minimum"] = std::max<double>(option.min, std::numeric_limits<int>::lowest());
            field["maximum"] = std::min<double>(option.max, std::numeric_limits<int>::max());
        }
        if (option.type == coEnum || option.type == coEnums) {
            field["enum"] = json::array();
            for (const auto &[value, code] : enum_values(option)) field["enum"].push_back(value);
        }
        result[name] = std::move(field);
    }
    std::cout << "\nSLICER_SCHEMA=" << result.dump() << '\n';
}
