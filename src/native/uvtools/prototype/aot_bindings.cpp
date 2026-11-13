#include <pybind11/pybind11.h>
#include <dlfcn.h>
#include <cstdint>
#include <memory>
#include <string>

PYBIND11_MODULE(uvtools_aot_probe, module) {
    module.def("metadata", [](const std::string& library, const std::string& file) {
        void* handle = dlopen(library.c_str(), RTLD_NOW | RTLD_LOCAL);
        if (!handle) {
            PyErr_SetString(PyExc_RuntimeError, dlerror());
            throw pybind11::error_already_set();
        }
        using Open = int (*)(const char*, int, std::uint32_t*, float*, float*, int*, float*, float*, int*, double*, double*, unsigned char**);
        using Free = void (*)(unsigned char*);
        auto open = reinterpret_cast<Open>(dlsym(handle, "uv_open_metadata"));
        auto free = reinterpret_cast<Free>(dlsym(handle, "uv_free"));
        if (!open || !free) {
            PyErr_SetString(PyExc_RuntimeError, "Native AOT entry points are unavailable");
            throw pybind11::error_already_set();
        }
        std::uint32_t layers = 0;
        float seconds = 0, milliliters = 0, volume = 0, recalculated = 0;
        int has_volume = 0;
        int stored_fields = 0;
        double stored_seconds = 0, stored_ml = 0;
        unsigned char* raw_error = nullptr;
        int status;
        {
            pybind11::gil_scoped_release release;
            status = open(file.c_str(), 0, &layers, &seconds, &milliliters, &has_volume, &volume, &recalculated, &stored_fields, &stored_seconds, &stored_ml, &raw_error);
        }
        std::unique_ptr<unsigned char, Free> error(raw_error, free);
        if (status != 0) {
            const std::string message = raw_error ? reinterpret_cast<char*>(raw_error) : "Unknown Native AOT error";
            PyErr_SetString(PyExc_RuntimeError, message.c_str());
            throw pybind11::error_already_set();
        }
        return pybind11::make_tuple(layers, seconds, milliliters);
    });
    module.attr("__all__") = pybind11::make_tuple("metadata");
}
