#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <coreclr_delegates.h>
#include <hostfxr.h>
#include <nethost.h>
#include <dlfcn.h>
#include <cstdint>
#include <memory>
#include <mutex>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

struct Metadata {
    std::uint32_t layers;
    float seconds;
    float milliliters;
    std::optional<float> image_volume_ml;
};

void* load_method(const std::string& runtime_config, const std::string& assembly,
                  const std::string& dotnet_root, const char* method) {
    static std::mutex mutex;
    std::lock_guard<std::mutex> lock(mutex);
    get_hostfxr_parameters options{sizeof(get_hostfxr_parameters), nullptr, dotnet_root.c_str()};
    std::vector<char> path(4096); size_t size = path.size();
    if (get_hostfxr_path(path.data(), &size, &options) != 0) throw std::runtime_error("hostfxr not found");
    static void* lib = nullptr;
    static std::string loaded_path;
    if (lib && loaded_path != path.data()) throw std::runtime_error("a different hostfxr is already loaded");
    if (!lib) {
        lib = dlopen(path.data(), RTLD_NOW | RTLD_LOCAL);
        if (lib) loaded_path = path.data();
    }
    if (!lib) throw std::runtime_error(dlerror());
    auto init = reinterpret_cast<hostfxr_initialize_for_runtime_config_fn>(dlsym(lib, "hostfxr_initialize_for_runtime_config"));
    auto get_delegate = reinterpret_cast<hostfxr_get_runtime_delegate_fn>(dlsym(lib, "hostfxr_get_runtime_delegate"));
    auto close = reinterpret_cast<hostfxr_close_fn>(dlsym(lib, "hostfxr_close"));
    if (!init || !get_delegate || !close) throw std::runtime_error("hostfxr exports missing");
    hostfxr_handle context = nullptr;
    auto init_status = init(runtime_config.c_str(), nullptr, &context);
    if (init_status < 0 || !context) throw std::runtime_error("runtime initialization failed");
    load_assembly_and_get_function_pointer_fn load = nullptr;
    auto status = get_delegate(context, hdt_load_assembly_and_get_function_pointer, reinterpret_cast<void**>(&load));
    close(context);
    if (status != 0 || !load) throw std::runtime_error("runtime delegate unavailable");
    void* result = nullptr;
    status = load(assembly.c_str(), "Probe, Probe", method, UNMANAGEDCALLERSONLY_METHOD, nullptr, &result);
    if (status != 0 || !result) throw std::runtime_error("managed entry point unavailable");
    return result;
}

Metadata metadata(const std::string& runtime_config, const std::string& assembly,
                  const std::string& dotnet_root, const std::string& file, bool full) {
    using Open = int (*)(const char*, int, std::uint32_t*, float*, float*, int*, float*);
    auto open = reinterpret_cast<Open>(load_method(runtime_config, assembly, dotnet_root, "OpenMetadata"));
    Metadata out{};
    int has_volume = 0;
    float volume = 0;
    auto status = open(file.c_str(), full ? 1 : 0, &out.layers, &out.seconds, &out.milliliters, &has_volume, &volume);
    if (status != 0) throw std::runtime_error("UVTools failed: " + std::to_string(status));
    if (has_volume) out.image_volume_ml = volume;
    return out;
}

pybind11::list preview_layers(const std::string& runtime_config, const std::string& assembly,
                              const std::string& dotnet_root, const std::string& file,
                              std::uint32_t first, std::uint32_t end) {
    if (first > end) throw pybind11::value_error("Invalid layer range");
    using Preview = int (*)(const char*, std::uint32_t, std::uint32_t, unsigned char**, int*);
    using Free = void (*)(unsigned char*);
    auto preview = reinterpret_cast<Preview>(load_method(runtime_config, assembly, dotnet_root, "PreviewLayers"));
    auto free = reinterpret_cast<Free>(load_method(runtime_config, assembly, dotnet_root, "Free"));
    unsigned char* raw = nullptr;
    int length = 0;
    int status = preview(file.c_str(), first, end, &raw, &length);
    std::unique_ptr<unsigned char, Free> data(raw, free);
    if (status == 4) throw pybind11::index_error("Layer range exceeds archive");
    if (status != 0) throw std::runtime_error("UVTools preview failed: " + std::to_string(status));
    if (length < 0 || (length > 0 && !raw)) throw std::runtime_error("Invalid preview data");
    std::size_t offset = 0;
    pybind11::list images;
    for (std::uint32_t index = first; index < end; ++index) {
        if (static_cast<std::size_t>(length) - offset < 4) throw std::runtime_error("Truncated preview data");
        std::uint32_t size = static_cast<std::uint32_t>(raw[offset]) |
            (static_cast<std::uint32_t>(raw[offset + 1]) << 8) |
            (static_cast<std::uint32_t>(raw[offset + 2]) << 16) |
            (static_cast<std::uint32_t>(raw[offset + 3]) << 24);
        offset += 4;
        if (size > static_cast<std::size_t>(length) - offset) throw std::runtime_error("Truncated preview image");
        images.append(pybind11::bytes(reinterpret_cast<const char*>(raw + offset), size));
        offset += size;
    }
    if (offset != static_cast<std::size_t>(length)) throw std::runtime_error("Unexpected preview data");
    return images;
}
PYBIND11_MODULE(uvtools_probe, m) {
    pybind11::class_<Metadata>(m, "Metadata")
      .def_readonly("layers", &Metadata::layers)
      .def_readonly("seconds", &Metadata::seconds)
      .def_readonly("milliliters", &Metadata::milliliters)
      .def_readonly("image_volume_ml", &Metadata::image_volume_ml);
    m.def("metadata", &metadata, pybind11::arg("runtime_config"), pybind11::arg("assembly"),
          pybind11::arg("dotnet_root"), pybind11::arg("file"), pybind11::arg("full") = false);
    m.def("preview_layers", &preview_layers);
    m.attr("__all__") = pybind11::make_tuple("Metadata", "metadata", "preview_layers");
}
