#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <coreclr_delegates.h>
#include <hostfxr.h>
#include <nethost.h>
#include <dlfcn.h>
#include <algorithm>
#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <memory>
#include <mutex>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

enum class Status { Success, InvalidArgument, UnsupportedFormat, Failure, LayerOutOfRange, NotFound, InvalidArchive, AlreadyExists, UnsupportedOutputFormat, ConversionRejected, UnrecognizedArchive, PermissionDenied };
struct UnsupportedArchiveError : std::runtime_error { using std::runtime_error::runtime_error; };
struct UnrecognizedArchiveError : std::runtime_error { using std::runtime_error::runtime_error; };
struct InvalidArchiveError : std::runtime_error { using std::runtime_error::runtime_error; };
struct UnsupportedConversionError : std::runtime_error { using std::runtime_error::runtime_error; };
struct IcuRuntimeError : std::runtime_error { using std::runtime_error::runtime_error; };
struct SslRuntimeError : std::runtime_error { using std::runtime_error::runtime_error; };
struct IncompatibleRuntimeError : std::runtime_error { using std::runtime_error::runtime_error; };

bool invariant_enabled(const char* value) {
    if (!value) return false;
    std::string normalized(value);
    std::transform(normalized.begin(), normalized.end(), normalized.begin(),
                   [](unsigned char character) { return static_cast<char>(std::tolower(character)); });
    return normalized == "true" || normalized == "1";
}

[[noreturn]] void raise_runtime_error(const std::string& detail) {
    PyErr_SetString(PyExc_RuntimeError, detail.c_str());
    throw pybind11::error_already_set();
}

void raise_archive_error(Status status, const std::string& file, const unsigned char* error) {
    const std::string detail = error ? reinterpret_cast<const char*>(error) : "";
    switch (status) {
        case Status::InvalidArgument: throw pybind11::value_error("Invalid UVTools arguments");
        case Status::UnsupportedFormat: throw UnsupportedArchiveError("Unsupported archive format: " + file);
        case Status::UnrecognizedArchive: throw UnrecognizedArchiveError("Archive content does not match a supported format: " + file);
        case Status::LayerOutOfRange: throw pybind11::index_error("Layer range exceeds archive");
        case Status::NotFound:
            PyErr_SetString(PyExc_FileNotFoundError, detail.c_str());
            throw pybind11::error_already_set();
        case Status::InvalidArchive: throw InvalidArchiveError(detail);
        case Status::PermissionDenied:
            PyErr_SetString(PyExc_PermissionError, detail.c_str());
            throw pybind11::error_already_set();
        case Status::AlreadyExists:
            PyErr_SetString(PyExc_FileExistsError, file.c_str());
            throw pybind11::error_already_set();
        case Status::UnsupportedOutputFormat: throw UnsupportedArchiveError("Unsupported output format: " + file);
        case Status::ConversionRejected: throw UnsupportedConversionError("UVTools rejected conversion to: " + file);
        case Status::Success: return;
        case Status::Failure: raise_runtime_error("UVTools: " + detail);
    }
    raise_runtime_error("Unknown UVTools status");
}

struct Metadata {
    std::uint32_t layers;
    float seconds;
    float milliliters;
    std::optional<float> image_volume_ml;
    std::optional<float> recalculated_material_ml;
    std::optional<double> stored_seconds;
    std::optional<double> stored_milliliters;
};

struct Thumbnail {
    std::uint32_t width;
    std::uint32_t height;
    std::string data;
};

struct ConversionResult {
    std::string output;
    std::uint32_t layers;
    std::optional<std::uint32_t> changed_layers;
    std::optional<std::uint64_t> changed_pixels;
    std::optional<std::uint32_t> max_difference;
};

enum class IssueType { Island, Overhang, ResinTrap, SuctionCup, TouchingBound, PrintHeight, EmptyLayer, Debug };
struct Issue {
    IssueType type;
    std::uint32_t first_layer, last_layer;
    std::int32_t x, y, width, height;
    std::uint32_t pixels;
};
struct Diagnostics {
    bool print_height_checked;
    std::vector<Issue> issues;
};
struct RepairResult {
    std::string output;
    std::uint32_t layers_before, layers_after;
    float height_before_mm, height_after_mm, seconds_before, seconds_after;
    std::vector<std::uint32_t> removed_layers;
};

void* load_method(const std::string& runtime_config, const std::string& assembly,
                  const std::string& dotnet_root, const char* method) {
    static std::mutex mutex;
    std::lock_guard<std::mutex> lock(mutex);
#ifdef __linux__
    static bool icu_loaded = false;
    if (!icu_loaded) {
        const auto directory = std::filesystem::path(runtime_config).parent_path();
        std::vector<void*> loaded;
        for (const auto* name : {"libicudata.so.72.1.0.3", "libicuuc.so.72.1.0.3", "libicui18n.so.72.1.0.3"}) {
            const auto file = directory / name;
            void* handle = dlopen(file.c_str(), RTLD_NOW | RTLD_LOCAL);
            if (!handle) {
                const std::string error = dlerror();
                for (auto* library : loaded) dlclose(library);
                throw IcuRuntimeError(error);
            }
            loaded.push_back(handle);
        }
        // The embedded runtime needs these handles for the lifetime of the process.
        icu_loaded = true;
    }
#endif
#ifdef __linux__
    static void* ssl = nullptr;
    if (!ssl) {
        const auto file = std::filesystem::path(runtime_config).parent_path() / ".dylibs/libssl.so.3";
        void* candidate = dlopen(file.c_str(), RTLD_NOW | RTLD_LOCAL);
        if (!candidate) throw SslRuntimeError(dlerror());
        const auto version = reinterpret_cast<unsigned long (*)()>(dlsym(candidate, "OpenSSL_version_num"));
        if (!version || (version() >> 28) != 3) {
            dlclose(candidate);
            throw SslRuntimeError("UVTools requires a compatible OpenSSL 3 library");
        }
        ssl = candidate;
    }
#endif
    get_hostfxr_parameters options{sizeof(get_hostfxr_parameters), nullptr, dotnet_root.c_str()};
    std::vector<char> path(4096); size_t size = path.size();
    if (get_hostfxr_path(path.data(), &size, &options) != 0) raise_runtime_error("hostfxr not found");
    static void* lib = nullptr;
    static std::string loaded_path;
    if (lib && loaded_path != path.data()) raise_runtime_error("a different hostfxr is already loaded");
    if (!lib) {
        lib = dlopen(path.data(), RTLD_NOW | RTLD_LOCAL);
        if (lib) loaded_path = path.data();
    }
    if (!lib) raise_runtime_error(dlerror());
    auto init = reinterpret_cast<hostfxr_initialize_for_runtime_config_fn>(dlsym(lib, "hostfxr_initialize_for_runtime_config"));
    auto get_delegate = reinterpret_cast<hostfxr_get_runtime_delegate_fn>(dlsym(lib, "hostfxr_get_runtime_delegate"));
    auto close = reinterpret_cast<hostfxr_close_fn>(dlsym(lib, "hostfxr_close"));
    if (!init || !get_delegate || !close) raise_runtime_error("hostfxr exports missing");
    hostfxr_handle context = nullptr;
    auto init_status = init(runtime_config.c_str(), nullptr, &context);
    constexpr std::int32_t host_incompatible_config = static_cast<std::int32_t>(0x800080a5u);
    if (init_status == host_incompatible_config)
        throw IncompatibleRuntimeError("The active .NET runtime is incompatible with UVTools");
    if (init_status < 0 || !context) raise_runtime_error("runtime initialization failed");
    if (init_status == 0 && invariant_enabled(std::getenv("DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"))) {
        close(context);
        throw IncompatibleRuntimeError("UVTools does not support .NET globalization-invariant mode");
    }
    constexpr int different_runtime_properties = 2;
    if (init_status == different_runtime_properties) {
        close(context);
        throw IncompatibleRuntimeError("The active .NET runtime has different configuration properties");
    }
    load_assembly_and_get_function_pointer_fn load = nullptr;
    auto status = get_delegate(context, hdt_load_assembly_and_get_function_pointer, reinterpret_cast<void**>(&load));
    close(context);
    if (status != 0 || !load) raise_runtime_error("runtime delegate unavailable");
    static bool culture_data_verified = false;
    if (!culture_data_verified) {
        void* check = nullptr;
        status = load(assembly.c_str(), "Probe, Probe", "HasCultureData", UNMANAGEDCALLERSONLY_METHOD, nullptr, &check);
        if (status != 0 || !check) raise_runtime_error("managed globalization check unavailable");
        if (!reinterpret_cast<int (*)()>(check)())
            throw IncompatibleRuntimeError("The .NET runtime uses globalization-invariant mode or lacks culture data");
        culture_data_verified = true;
    }
    void* result = nullptr;
    status = load(assembly.c_str(), "Probe, Probe", method, UNMANAGEDCALLERSONLY_METHOD, nullptr, &result);
    if (status != 0 || !result) raise_runtime_error("managed entry point unavailable");
    return result;
}

Metadata metadata(const std::string& runtime_config, const std::string& assembly,
                  const std::string& dotnet_root, const std::string& file, bool full) {
    using Open = int (*)(const char*, int, std::uint32_t*, float*, float*, int*, float*, float*, int*, double*, double*, unsigned char**);
    using Free = void (*)(unsigned char*);
    auto open = reinterpret_cast<Open>(load_method(runtime_config, assembly, dotnet_root, "OpenMetadata"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    Metadata out{};
    int has_volume = 0;
    float volume = 0;
    float recalculated = 0;
    int stored_fields = 0;
    double stored_seconds = 0, stored_ml = 0;
    unsigned char* raw_error = nullptr;
    Status status;
    {
        pybind11::gil_scoped_release release;
        status = static_cast<Status>(open(file.c_str(), full ? 1 : 0, &out.layers, &out.seconds, &out.milliliters, &has_volume, &volume, &recalculated, &stored_fields, &stored_seconds, &stored_ml, &raw_error));
    }
    std::unique_ptr<unsigned char, Free> error(raw_error, free);
    raise_archive_error(status, file, raw_error);
    if (has_volume) {
        out.image_volume_ml = volume;
        out.recalculated_material_ml = recalculated;
    }
    if (stored_fields & 1) out.stored_seconds = stored_seconds;
    if (stored_fields & 2) out.stored_milliliters = stored_ml;
    return out;
}

ConversionResult convert(const std::string& runtime_config, const std::string& assembly,
                         const std::string& dotnet_root, const std::string& file, const std::string& output) {
    using Convert = int (*)(const char*, const char*, std::uint32_t*, int*, std::uint32_t*, std::uint64_t*, std::uint32_t*, unsigned char**);
    using Free = void (*)(unsigned char*);
    auto call = reinterpret_cast<Convert>(load_method(runtime_config, assembly, dotnet_root, "Convert"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    std::uint32_t layers = 0;
    std::uint32_t changed_layers = 0;
    std::uint64_t changed_pixels = 0;
    std::uint32_t max_difference = 0;
    int compared = 0;
    unsigned char* raw_error = nullptr;
    Status status;
    {
        pybind11::gil_scoped_release release;
        status = static_cast<Status>(call(file.c_str(), output.c_str(), &layers, &compared, &changed_layers, &changed_pixels, &max_difference, &raw_error));
    }
    std::unique_ptr<unsigned char, Free> error(raw_error, free);
    raise_archive_error(status, status == Status::AlreadyExists || status == Status::UnsupportedOutputFormat || status == Status::ConversionRejected ? output : file, raw_error);
    return {output, layers, compared ? std::optional<std::uint32_t>(changed_layers) : std::nullopt,
            compared ? std::optional<std::uint64_t>(changed_pixels) : std::nullopt,
            compared ? std::optional<std::uint32_t>(max_difference) : std::nullopt};
}

Diagnostics diagnostics(const std::string& runtime_config, const std::string& assembly,
                        const std::string& dotnet_root, const std::string& file) {
    using Read = int (*)(const char*, unsigned char**, int*, unsigned char**);
    using Free = void (*)(unsigned char*);
    auto read = reinterpret_cast<Read>(load_method(runtime_config, assembly, dotnet_root, "Diagnostics"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    unsigned char *raw = nullptr, *raw_error = nullptr;
    int length = 0;
    Status status;
    {
        pybind11::gil_scoped_release release;
        status = static_cast<Status>(read(file.c_str(), &raw, &length, &raw_error));
    }
    std::unique_ptr<unsigned char, Free> data(raw, free), error(raw_error, free);
    raise_archive_error(status, file, raw_error);
    if (length < 5 || !raw || raw[0] > 1) raise_runtime_error("Invalid diagnostic data");
    std::size_t offset = 1;
    auto next = [&]() -> std::uint32_t {
        if (static_cast<std::size_t>(length) - offset < 4) raise_runtime_error("Truncated diagnostic data");
        const auto value = static_cast<std::uint32_t>(raw[offset]) |
            (static_cast<std::uint32_t>(raw[offset + 1]) << 8) |
            (static_cast<std::uint32_t>(raw[offset + 2]) << 16) |
            (static_cast<std::uint32_t>(raw[offset + 3]) << 24);
        offset += 4;
        return value;
    };
    Diagnostics result{raw[0] != 0, {}};
    auto count = next();
    if (count != (static_cast<std::size_t>(length) - offset) / 32 ||
        (static_cast<std::size_t>(length) - offset) % 32) raise_runtime_error("Invalid diagnostic count");
    for (std::uint32_t index = 0; index < count; ++index) {
        auto type = next();
        if (type > 7) raise_runtime_error("Unknown diagnostic type");
        auto first = next(), last = next();
        auto x = next(), y = next(), width = next(), height = next();
        auto pixels = next();
        if (x > INT32_MAX || y > INT32_MAX || width > INT32_MAX || height > INT32_MAX)
            raise_runtime_error("Invalid diagnostic bounds");
        result.issues.push_back({static_cast<IssueType>(type), first, last,
            static_cast<std::int32_t>(x), static_cast<std::int32_t>(y),
            static_cast<std::int32_t>(width), static_cast<std::int32_t>(height), pixels});
    }
    return result;
}

RepairResult remove_empty_layers(const std::string& runtime_config, const std::string& assembly,
                                 const std::string& dotnet_root, const std::string& file,
                                 const std::string& output) {
    using Repair = int (*)(const char*, const char*, std::uint32_t*, std::uint32_t*, float*, float*, float*, float*, std::uint32_t**, std::uint32_t*, unsigned char**);
    using Free = void (*)(unsigned char*);
    auto repair = reinterpret_cast<Repair>(load_method(runtime_config, assembly, dotnet_root, "RemoveEmptyLayers"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    std::uint32_t before = 0, after = 0;
    float height_before = 0, height_after = 0, seconds_before = 0, seconds_after = 0;
    std::uint32_t* raw_removed = nullptr;
    std::uint32_t removed_count = 0;
    unsigned char* raw_error = nullptr;
    Status status;
    {
        pybind11::gil_scoped_release release;
        status = static_cast<Status>(repair(file.c_str(), output.c_str(), &before, &after, &height_before, &height_after, &seconds_before, &seconds_after, &raw_removed, &removed_count, &raw_error));
    }
    std::unique_ptr<unsigned char, Free> error(raw_error, free);
    std::unique_ptr<unsigned char, Free> removed_data(reinterpret_cast<unsigned char*>(raw_removed), free);
    raise_archive_error(status, status == Status::AlreadyExists || status == Status::UnsupportedOutputFormat ? output : file, raw_error);
    if (after > before || removed_count != before - after || (removed_count && !raw_removed))
        raise_runtime_error("Invalid removed layer report");
    std::vector<std::uint32_t> removed_layers;
    for (std::uint32_t index = 0; index < removed_count; ++index) {
        auto layer = raw_removed[index];
        if (layer >= before || (!removed_layers.empty() && layer <= removed_layers.back()))
            raise_runtime_error("Invalid removed layer index");
        removed_layers.push_back(layer);
    }
    return {output, before, after, height_before, height_after, seconds_before, seconds_after, std::move(removed_layers)};
}

std::vector<Thumbnail> thumbnails(const std::string& runtime_config, const std::string& assembly,
                                  const std::string& dotnet_root, const std::string& file) {
    using Read = int (*)(const char*, unsigned char**, int*, unsigned char**);
    using Free = void (*)(unsigned char*);
    auto read = reinterpret_cast<Read>(load_method(runtime_config, assembly, dotnet_root, "Thumbnails"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    unsigned char* raw = nullptr;
    unsigned char* raw_error = nullptr;
    int length = 0;
    Status status;
    {
        pybind11::gil_scoped_release release;
        status = static_cast<Status>(read(file.c_str(), &raw, &length, &raw_error));
    }
    std::unique_ptr<unsigned char, Free> data(raw, free);
    std::unique_ptr<unsigned char, Free> error(raw_error, free);
    raise_archive_error(status, file, raw_error);
    if (length < 4 || !raw) raise_runtime_error("Invalid thumbnail data");
    size_t offset = 0;
    auto next = [&]() -> std::uint32_t {
        if (static_cast<size_t>(length) - offset < 4) raise_runtime_error("Truncated thumbnail data");
        const auto value = static_cast<std::uint32_t>(raw[offset]) |
            (static_cast<std::uint32_t>(raw[offset + 1]) << 8) |
            (static_cast<std::uint32_t>(raw[offset + 2]) << 16) |
            (static_cast<std::uint32_t>(raw[offset + 3]) << 24);
        offset += 4;
        return value;
    };
    const auto count = next();
    std::vector<Thumbnail> result;
    for (std::uint32_t index = 0; index < count; ++index) {
        const auto width = next(), height = next(), size = next();
        if (!width || !height || size > static_cast<size_t>(length) - offset)
            raise_runtime_error("Invalid thumbnail image");
        result.push_back({width, height, std::string(reinterpret_cast<const char*>(raw + offset), size)});
        offset += size;
    }
    if (offset != static_cast<size_t>(length)) raise_runtime_error("Unexpected thumbnail data");
    return result;
}

pybind11::list preview_layers(const std::string& runtime_config, const std::string& assembly,
                              const std::string& dotnet_root, const std::string& file,
                              std::uint32_t first, std::uint32_t end) {
    if (first > end) throw pybind11::value_error("Invalid layer range");
    using Preview = int (*)(const char*, std::uint32_t, std::uint32_t, unsigned char**, int*, unsigned char**);
    using Free = void (*)(unsigned char*);
    auto preview = reinterpret_cast<Preview>(load_method(runtime_config, assembly, dotnet_root, "PreviewLayers"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    unsigned char* raw = nullptr;
    int length = 0;
    unsigned char* raw_error = nullptr;
    Status status;
    {
        pybind11::gil_scoped_release release;
        status = static_cast<Status>(preview(file.c_str(), first, end, &raw, &length, &raw_error));
    }
    std::unique_ptr<unsigned char, Free> data(raw, free);
    std::unique_ptr<unsigned char, Free> error(raw_error, free);
    raise_archive_error(status, file, raw_error);
    if (length < 0 || (length > 0 && !raw)) raise_runtime_error("Invalid preview data");
    std::size_t offset = 0;
    pybind11::list images;
    for (std::uint32_t index = first; index < end; ++index) {
        if (static_cast<std::size_t>(length) - offset < 4) raise_runtime_error("Truncated preview data");
        std::uint32_t size = static_cast<std::uint32_t>(raw[offset]) |
            (static_cast<std::uint32_t>(raw[offset + 1]) << 8) |
            (static_cast<std::uint32_t>(raw[offset + 2]) << 16) |
            (static_cast<std::uint32_t>(raw[offset + 3]) << 24);
        offset += 4;
        if (size > static_cast<std::size_t>(length) - offset) raise_runtime_error("Truncated preview image");
        images.append(pybind11::bytes(reinterpret_cast<const char*>(raw + offset), size));
        offset += size;
    }
    if (offset != static_cast<std::size_t>(length)) raise_runtime_error("Unexpected preview data");
    return images;
}
PYBIND11_MODULE(uvtools_probe, m) {
    pybind11::register_exception<UnsupportedArchiveError>(m, "UnsupportedArchiveError", PyExc_ValueError);
    pybind11::register_exception<UnrecognizedArchiveError>(m, "UnrecognizedArchiveError", PyExc_ValueError);
    pybind11::register_exception<InvalidArchiveError>(m, "InvalidArchiveError", PyExc_ValueError);
    pybind11::register_exception<UnsupportedConversionError>(m, "UnsupportedConversionError", PyExc_ValueError);
    pybind11::register_exception<IcuRuntimeError>(m, "IcuRuntimeError", PyExc_RuntimeError);
    pybind11::register_exception<SslRuntimeError>(m, "SslRuntimeError", PyExc_RuntimeError);
    pybind11::register_exception<IncompatibleRuntimeError>(m, "IncompatibleRuntimeError", PyExc_RuntimeError);
    pybind11::enum_<IssueType>(m, "IssueType")
      .value("ISLAND", IssueType::Island).value("OVERHANG", IssueType::Overhang)
      .value("RESIN_TRAP", IssueType::ResinTrap).value("SUCTION_CUP", IssueType::SuctionCup)
      .value("TOUCHING_BOUND", IssueType::TouchingBound).value("PRINT_HEIGHT", IssueType::PrintHeight)
      .value("EMPTY_LAYER", IssueType::EmptyLayer).value("DEBUG", IssueType::Debug);
    pybind11::class_<Issue>(m, "Issue")
      .def_readonly("type", &Issue::type).def_readonly("first_layer", &Issue::first_layer)
      .def_readonly("last_layer", &Issue::last_layer).def_readonly("x", &Issue::x)
      .def_readonly("y", &Issue::y).def_readonly("width", &Issue::width)
      .def_readonly("height", &Issue::height).def_readonly("pixels", &Issue::pixels);
    pybind11::class_<Diagnostics>(m, "Diagnostics")
      .def_readonly("print_height_checked", &Diagnostics::print_height_checked)
      .def_readonly("issues", &Diagnostics::issues);
    pybind11::class_<RepairResult>(m, "RepairResult")
      .def_readonly("output", &RepairResult::output)
      .def_readonly("layers_before", &RepairResult::layers_before)
      .def_readonly("layers_after", &RepairResult::layers_after)
      .def_readonly("height_before_mm", &RepairResult::height_before_mm)
      .def_readonly("height_after_mm", &RepairResult::height_after_mm)
      .def_readonly("seconds_before", &RepairResult::seconds_before)
      .def_readonly("seconds_after", &RepairResult::seconds_after)
      .def_readonly("removed_layers", &RepairResult::removed_layers);
    pybind11::class_<Metadata>(m, "Metadata")
      .def_readonly("layers", &Metadata::layers)
      .def_readonly("seconds", &Metadata::seconds)
      .def_readonly("milliliters", &Metadata::milliliters)
      .def_readonly("image_volume_ml", &Metadata::image_volume_ml)
      .def_readonly("recalculated_material_ml", &Metadata::recalculated_material_ml)
      .def_readonly("stored_seconds", &Metadata::stored_seconds)
      .def_readonly("stored_milliliters", &Metadata::stored_milliliters);
    pybind11::class_<Thumbnail>(m, "Thumbnail")
      .def_readonly("width", &Thumbnail::width)
      .def_readonly("height", &Thumbnail::height)
      .def_property_readonly("data", [](const Thumbnail& image) { return pybind11::bytes(image.data); })
      .def_property_readonly("source", [](const Thumbnail&) { return "unknown"; })
      .def_property_readonly("processing", [](const Thumbnail&) { return "uvtools"; })
      .def_property_readonly("format", [](const Thumbnail&) { return "PNG"; });
    pybind11::class_<ConversionResult>(m, "ConversionResult")
      .def_readonly("output", &ConversionResult::output)
      .def_readonly("layers", &ConversionResult::layers)
      .def_readonly("changed_layers", &ConversionResult::changed_layers)
      .def_readonly("changed_pixels", &ConversionResult::changed_pixels)
      .def_readonly("max_difference", &ConversionResult::max_difference)
      .def_property_readonly("losses", [](const ConversionResult&) { return "unknown"; });
    m.def("metadata", &metadata, pybind11::arg("runtime_config"), pybind11::arg("assembly"),
          pybind11::arg("dotnet_root"), pybind11::arg("file"), pybind11::arg("full") = false);
    m.def("preview_layers", &preview_layers);
    m.def("thumbnails", &thumbnails);
    m.def("convert", &convert);
    m.def("diagnostics", &diagnostics);
    m.def("remove_empty_layers", &remove_empty_layers);
    m.attr("__all__") = pybind11::make_tuple("ConversionResult", "Diagnostics", "IcuRuntimeError", "SslRuntimeError", "IncompatibleRuntimeError", "Issue", "IssueType", "InvalidArchiveError", "Metadata", "RepairResult", "Thumbnail", "UnrecognizedArchiveError", "UnsupportedArchiveError", "UnsupportedConversionError", "convert", "diagnostics", "metadata", "preview_layers", "remove_empty_layers", "thumbnails");
}
