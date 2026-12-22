cmake_minimum_required(VERSION 3.25)
project(orca_profile_tools LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(SLICER_ENGINE_BACKEND orca)
find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
execute_process(COMMAND "${Python_EXECUTABLE}" -m pybind11 --cmakedir
    OUTPUT_VARIABLE pybind11_DIR OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
add_subdirectory("${CMAKE_CURRENT_LIST_DIR}/../../core" "${CMAKE_CURRENT_BINARY_DIR}/core")
include("${CMAKE_CURRENT_LIST_DIR}/resolver.cmake")
