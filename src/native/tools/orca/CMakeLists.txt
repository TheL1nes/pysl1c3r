cmake_minimum_required(VERSION 3.25)
project(orca_profile_tools LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(SLICER_ENGINE_BACKEND orca)
find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
execute_process(COMMAND "${Python_EXECUTABLE}" -m pybind11 --cmakedir
    OUTPUT_VARIABLE pybind11_DIR OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
add_subdirectory("${CMAKE_CURRENT_LIST_DIR}/../../core" "${CMAKE_CURRENT_BINARY_DIR}/core")
execute_process(COMMAND git -C "${SLICER_ENGINE_SOURCE}" rev-parse HEAD
    OUTPUT_VARIABLE ORCA_SOURCE_REVISION OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
add_executable(orca_profile_resolver profile_resolver.cpp)
set_target_properties(orca_profile_resolver PROPERTIES MACOSX_BUNDLE OFF)
target_link_libraries(orca_profile_resolver PRIVATE slicer_core)
target_compile_definitions(orca_profile_resolver PRIVATE ORCA_SOURCE_REVISION="${ORCA_SOURCE_REVISION}")
