cmake_minimum_required(VERSION 3.25)
project(slicer_engine LANGUAGES NONE)
if(NOT CMAKE_SYSTEM_NAME MATCHES "^(Linux|Darwin)$")
    message(FATAL_ERROR "pysl1c3r currently supports Linux and macOS")
endif()
set(SLICER_ENGINE_NATIVE_DIRECTORY "" CACHE PATH "Previously built native libraries and licenses")
set(SLICER_ENGINE_UVTOOLS_BUNDLE "" CACHE PATH "Previously built UVTools runtime bundle")
set(SLICER_ENGINE_BACKENDS "prusa;orca;dragonfruit" CACHE STRING "Native backends to build")
find_package(Python REQUIRED COMPONENTS Interpreter)
foreach(engine IN LISTS SLICER_ENGINE_BACKENDS)
    if(NOT engine MATCHES "^(prusa|orca|dragonfruit)$")
        message(FATAL_ERROR "Unknown native backend: ${engine}")
    endif()
endforeach()
set(uvtools_directory "${SLICER_ENGINE_UVTOOLS_BUNDLE}")
if("prusa" IN_LIST SLICER_ENGINE_BACKENDS AND "orca" IN_LIST SLICER_ENGINE_BACKENDS AND "dragonfruit" IN_LIST SLICER_ENGINE_BACKENDS)
    if(NOT uvtools_directory AND SLICER_ENGINE_NATIVE_DIRECTORY)
        set(uvtools_directory "${SLICER_ENGINE_NATIVE_DIRECTORY}/pysl1c3r/engines/uvtools")
    endif()
    if(NOT uvtools_directory)
        message(FATAL_ERROR "Full builds require a UVTools bundle; see README.md for source-build instructions")
    endif()
endif()
if(uvtools_directory)
    execute_process(COMMAND "${Python_EXECUTABLE}" -c
        "import sys
from pathlib import Path
from scripts.native_artifacts import validate_uvtools_directory
validate_uvtools_directory(Path(sys.argv[1]))"
        "${uvtools_directory}"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        COMMAND_ERROR_IS_FATAL ANY)
endif()
if(SLICER_ENGINE_UVTOOLS_BUNDLE)
    install(DIRECTORY "${SLICER_ENGINE_UVTOOLS_BUNDLE}/"
        DESTINATION pysl1c3r/engines/uvtools COMPONENT python USE_SOURCE_PERMISSIONS)
endif()
if(SLICER_ENGINE_NATIVE_DIRECTORY)
    foreach(engine IN LISTS SLICER_ENGINE_BACKENDS)
        if(engine STREQUAL "dragonfruit")
            set(binding "dragonfruit/bindings")
            set(license "dragonfruit/LICENSE")
            if(NOT EXISTS "${SLICER_ENGINE_NATIVE_DIRECTORY}/pysl1c3r/licenses/dragonfruit/crates/crates.json")
                message(FATAL_ERROR "Missing Dragonfruit crate notices in prebuilt artifact")
            endif()
        else()
            set(binding "${engine}_slicer/${engine}")
            set(license "${engine}-LICENSE")
        endif()
        if(NOT EXISTS "${SLICER_ENGINE_NATIVE_DIRECTORY}/pysl1c3r/licenses/${license}")
            message(FATAL_ERROR "Missing ${engine} license in prebuilt artifact")
        endif()
        file(GLOB binding_files "${SLICER_ENGINE_NATIVE_DIRECTORY}/pysl1c3r/engines/${binding}*.so")
        if(NOT binding_files)
            message(FATAL_ERROR "Missing prebuilt binding: ${binding}")
        endif()
    endforeach()
    install(DIRECTORY "${SLICER_ENGINE_NATIVE_DIRECTORY}/pysl1c3r/" DESTINATION pysl1c3r COMPONENT python)
    install(FILES LICENSE DESTINATION pysl1c3r/licenses COMPONENT python)
    return()
endif()
set(cpp_engines ${SLICER_ENGINE_BACKENDS})
list(REMOVE_ITEM cpp_engines dragonfruit)
if(cpp_engines)
    enable_language(CXX)
    find_package(Python REQUIRED COMPONENTS Development.Module)
    execute_process(COMMAND "${Python_EXECUTABLE}" -m pybind11 --cmakedir
        OUTPUT_VARIABLE pybind11_DIR OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
    find_package(pybind11 CONFIG REQUIRED)
    include(ExternalProject)
    set(build_jobs "$ENV{CMAKE_BUILD_PARALLEL_LEVEL}")
    if(NOT build_jobs)
        set(build_jobs 1)
    endif()
    set(SLICER_ENGINE_ORCA_DEPS_PREFIX "" CACHE PATH "Orca-specific dependency prefix")
    foreach(engine IN LISTS cpp_engines)
        string(TOUPPER "${engine}" ENGINE)
        set(SLICER_ENGINE_${ENGINE}_SOURCE "" CACHE PATH "Pinned ${engine} source checkout")
        set(engine_prefix "${CMAKE_PREFIX_PATH}")
        set(engine_dependencies)
        if(APPLE AND LIBLZMA_LIBRARY_RELEASE)
            list(APPEND engine_dependencies
                "-DLIBLZMA_LIBRARY_RELEASE:FILEPATH=${LIBLZMA_LIBRARY_RELEASE}")
        endif()
        if(engine STREQUAL "orca" AND SLICER_ENGINE_ORCA_DEPS_PREFIX)
            list(PREPEND engine_prefix "${SLICER_ENGINE_ORCA_DEPS_PREFIX}")
            if(EXISTS "${SLICER_ENGINE_ORCA_DEPS_PREFIX}/include/expat.h" AND
               EXISTS "${SLICER_ENGINE_ORCA_DEPS_PREFIX}/lib/libexpat.a")
                list(APPEND engine_dependencies
                    "-DEXPAT_INCLUDE_DIR:PATH=${SLICER_ENGINE_ORCA_DEPS_PREFIX}/include"
                    "-DEXPAT_LIBRARY:FILEPATH=${SLICER_ENGINE_ORCA_DEPS_PREFIX}/lib/libexpat.a")
            endif()
        endif()
        string(REPLACE ";" "|" dependency_prefix "${engine_prefix}")
        ExternalProject_Add(${engine}
            LIST_SEPARATOR "|"
            SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/src/native/core"
            BINARY_DIR "${CMAKE_CURRENT_BINARY_DIR}/${engine}"
            CMAKE_ARGS
                -DSLICER_ENGINE_BACKEND=${engine}
                -DSLICER_ENGINE_SOURCE=${SLICER_ENGINE_${ENGINE}_SOURCE}
                "-DCMAKE_PREFIX_PATH:STRING=${dependency_prefix}"
                ${engine_dependencies}
                -DOPENVDB_FIND_MODULE_PATH=${OPENVDB_FIND_MODULE_PATH}
                -DLIBNOISE_LIBRARY=${LIBNOISE_LIBRARY}
                -Dpybind11_DIR=${pybind11_DIR}
                -DPython_EXECUTABLE=${Python_EXECUTABLE}
                -DCMAKE_OSX_ARCHITECTURES=${CMAKE_OSX_ARCHITECTURES}
                -DCMAKE_OSX_DEPLOYMENT_TARGET=${CMAKE_OSX_DEPLOYMENT_TARGET}
                -DCMAKE_OSX_SYSROOT=${CMAKE_OSX_SYSROOT}
                -DCMAKE_BUILD_TYPE=Release
                -DCMAKE_INSTALL_PREFIX=${CMAKE_CURRENT_BINARY_DIR}/stage
            BUILD_COMMAND ${CMAKE_COMMAND} --build <BINARY_DIR> --target ${engine} --parallel ${build_jobs}
            INSTALL_COMMAND ${CMAKE_COMMAND} --install <BINARY_DIR> --component python
            BUILD_ALWAYS TRUE
        )
    endforeach()
endif()
set(build_dragonfruit OFF)
if("dragonfruit" IN_LIST SLICER_ENGINE_BACKENDS)
    set(build_dragonfruit ON)
    find_program(CARGO_EXECUTABLE cargo REQUIRED)
    find_program(RUSTC_EXECUTABLE rustc REQUIRED)
    set(rust_target "${CMAKE_CURRENT_BINARY_DIR}/rust")
    set(rust_library "${rust_target}/release/libbindings${CMAKE_SHARED_LIBRARY_SUFFIX}")
    add_custom_target(dragonfruit ALL
        COMMAND ${CMAKE_COMMAND} -E env PYO3_PYTHON=${Python_EXECUTABLE}
            ${CARGO_EXECUTABLE} build --manifest-path ${CMAKE_CURRENT_SOURCE_DIR}/src/native/dragonfruit/Cargo.toml
            --target-dir ${rust_target} --release --locked --features pyo3/extension-module --jobs 1
        BYPRODUCTS "${rust_library}"
        VERBATIM)
    install(FILES "${rust_library}" DESTINATION pysl1c3r/engines/dragonfruit RENAME "bindings${CMAKE_SHARED_MODULE_SUFFIX}" COMPONENT python)
endif()
foreach(engine IN LISTS cpp_engines)
    install(DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/stage/pysl1c3r/engines/${engine}_slicer/"
        DESTINATION pysl1c3r/engines/${engine}_slicer COMPONENT python)
    install(FILES "${CMAKE_CURRENT_BINARY_DIR}/stage/pysl1c3r/licenses/${engine}-LICENSE"
        DESTINATION pysl1c3r/licenses COMPONENT python)
    install(DIRECTORY src/native/licenses/${engine} DESTINATION pysl1c3r/licenses COMPONENT python)
endforeach()
if(APPLE)
    foreach(engine IN LISTS SLICER_ENGINE_BACKENDS)
        if(engine STREQUAL "dragonfruit")
            set(engine_directory dragonfruit)
        else()
            set(engine_directory "${engine}_slicer")
        endif()
        install(CODE "
            execute_process(COMMAND \"${Python_EXECUTABLE}\"
                \"${CMAKE_CURRENT_SOURCE_DIR}/scripts/macos_native_notices.py\"
                \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/pysl1c3r/engines/${engine_directory}\"
                \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/pysl1c3r/licenses/${engine}/system-macos\"
                COMMAND_ERROR_IS_FATAL ANY)
        " COMPONENT python)
    endforeach()
else()
    configure_file(src/native/core/install_dependencies.cmake.in install_dependencies.cmake @ONLY)
    install(SCRIPT "${CMAKE_CURRENT_BINARY_DIR}/install_dependencies.cmake" COMPONENT python)
    foreach(engine IN LISTS SLICER_ENGINE_BACKENDS)
        install(CODE "
            execute_process(COMMAND \"${Python_EXECUTABLE}\"
                \"${CMAKE_CURRENT_SOURCE_DIR}/scripts/linux_native_notices.py\"
                \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/pysl1c3r/engines/lib\"
                \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/pysl1c3r/licenses/${engine}/system-linux\"
                COMMAND_ERROR_IS_FATAL ANY)
        " COMPONENT python)
    endforeach()
endif()
install(FILES LICENSE DESTINATION pysl1c3r/licenses COMPONENT python)
if(build_dragonfruit)
    install(FILES LICENSE DESTINATION pysl1c3r/licenses/dragonfruit COMPONENT python)
    install(CODE "
        execute_process(COMMAND \"${Python_EXECUTABLE}\"
            \"${CMAKE_CURRENT_SOURCE_DIR}/scripts/rust_native_notices.py\"
            \"${CARGO_EXECUTABLE}\" \"${RUSTC_EXECUTABLE}\"
            \"${CMAKE_CURRENT_SOURCE_DIR}/src/native/dragonfruit/Cargo.toml\"
            \"${CMAKE_CURRENT_SOURCE_DIR}/src/native/dragonfruit/notices\"
            \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/pysl1c3r/licenses/dragonfruit/crates\"
            COMMAND_ERROR_IS_FATAL ANY)
    " COMPONENT python)
    install(FILES src/native/dragonfruit/notices/README.md
        DESTINATION pysl1c3r/licenses/dragonfruit RENAME CRATE-NOTICES.md COMPONENT python)
    install(FILES src/native/dragonfruit/core/SOURCES.json
        DESTINATION pysl1c3r/licenses/dragonfruit COMPONENT python)
    install(DIRECTORY src/native/dragonfruit/plugins/
        DESTINATION pysl1c3r/licenses/dragonfruit/plugins COMPONENT python
        FILES_MATCHING PATTERN "LICENSE*")
    install(FILES src/native/dragonfruit/core/lumen/LICENSE-MIT src/native/dragonfruit/core/lumen/LICENSE-APACHE
        DESTINATION pysl1c3r/licenses/dragonfruit/lumen COMPONENT python)
endif()
