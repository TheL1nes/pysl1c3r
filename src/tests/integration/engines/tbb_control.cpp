#include <oneapi/tbb/global_control.h>
#include <cstddef>

extern "C" void limit_workers()
{
    static oneapi::tbb::global_control limit(
        oneapi::tbb::global_control::max_allowed_parallelism, 1);
}

extern "C" std::size_t active_workers()
{
    return oneapi::tbb::global_control::active_value(
        oneapi::tbb::global_control::max_allowed_parallelism);
}
