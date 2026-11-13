#include <pybind11/pybind11.h>
#include <coreclr_delegates.h>
#include <hostfxr.h>
#include <nethost.h>
#include <dlfcn.h>
#include <cstdint>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>

struct Metadata { std::uint32_t layers; float seconds; float milliliters; };

Metadata metadata(const std::string& runtime_config, const std::string& assembly,
                  const std::string& dotnet_root, const std::string& file) {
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
    using Open = int (*)(const char*, std::uint32_t*, float*, float*);
    Open open = nullptr;
    status = load(assembly.c_str(), "Probe, Probe", "OpenMetadata", UNMANAGEDCALLERSONLY_METHOD, nullptr, reinterpret_cast<void**>(&open));
    if (status != 0 || !open) throw std::runtime_error("managed entry point unavailable");
    Metadata out{};
    status = open(file.c_str(), &out.layers, &out.seconds, &out.milliliters);
    if (status != 0) throw std::runtime_error("UVTools failed: " + std::to_string(status));
    return out;
}
PYBIND11_MODULE(uvtools_probe, m) {
    pybind11::class_<Metadata>(m, "Metadata")
      .def_readonly("layers", &Metadata::layers)
      .def_readonly("seconds", &Metadata::seconds)
      .def_readonly("milliliters", &Metadata::milliliters);
    m.def("metadata", &metadata);
    m.attr("__all__") = pybind11::make_tuple("Metadata", "metadata");
}
