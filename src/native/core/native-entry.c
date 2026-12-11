#define CONCATENATE_INNER(a, b) a##b
#define CONCATENATE(a, b) CONCATENATE_INNER(a, b)

extern void *CONCATENATE(PyInit_, SLICER_ENGINE_MODULE)(void);

void *link_native_core(void) {
    return CONCATENATE(PyInit_, SLICER_ENGINE_MODULE)();
}
