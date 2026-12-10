cmake_minimum_required(VERSION 3.25)
project(pysl1c3r LANGUAGES NONE)
if(SKBUILD_STATE STREQUAL "sdist")
    set(occt_sources "${CMAKE_CURRENT_SOURCE_DIR}/src/native/occt-sources")
    file(MAKE_DIRECTORY "${occt_sources}")
    file(DOWNLOAD
        https://github.com/Open-Cascade-SAS/OCCT/archive/refs/tags/V7_6_1.zip
        "${occt_sources}/V7_6_1.zip"
        EXPECTED_HASH SHA256=b7cf65430d6f099adc9df1749473235de7941120b5b5dd356067d12d0909b1d3
        TLS_VERIFY ON)
    file(DOWNLOAD
        https://github.com/Open-Cascade-SAS/OCCT/archive/refs/tags/V8_0_1.zip
        "${occt_sources}/V8_0_1.zip"
        EXPECTED_HASH SHA256=7c033d917ee8f040c0512d289dcc5f02c148889d5bac17c3e25639accb44f0da
        TLS_VERIFY ON)
    file(READ "${CMAKE_CURRENT_SOURCE_DIR}/src/native/core/prusa-revision.txt" prusa_revision)
    file(READ "${CMAKE_CURRENT_SOURCE_DIR}/src/native/core/orca-revision.txt" orca_revision)
    string(STRIP "${prusa_revision}" prusa_revision)
    string(STRIP "${orca_revision}" orca_revision)
    file(DOWNLOAD
        "https://raw.githubusercontent.com/prusa3d/PrusaSlicer/${prusa_revision}/deps/+OCCT/occt_toolkit.cmake"
        "${occt_sources}/prusa-occt-toolkit.cmake"
        EXPECTED_HASH SHA256=f0bc9c5e099925ab0f34f4c37f667d9a981ef592a9491fc092c4ddcb3b6c82e0
        TLS_VERIFY ON)
    file(DOWNLOAD
        "https://raw.githubusercontent.com/SoftFever/OrcaSlicer/${orca_revision}/deps/OCCT/0001-BRepMesh-seam-pcurve-selection.patch"
        "${occt_sources}/orca-0001.patch"
        EXPECTED_HASH SHA256=652d13689016f44bdde8012d73c885fda4e803a5ee4a6ea2cf0d570d5982cf72
        TLS_VERIFY ON)
    file(DOWNLOAD
        "https://raw.githubusercontent.com/SoftFever/OrcaSlicer/${orca_revision}/deps/OCCT/0002-BRepGraph-MSVC-ARM64-ICE-workaround.patch"
        "${occt_sources}/orca-0002.patch"
        EXPECTED_HASH SHA256=2bac4bf5c6935b569b7f9b2bd853ee40525626cd5c9bb85df8937fb96f8a13a7
        TLS_VERIFY ON)
    return()
endif()
if(NOT CMAKE_SYSTEM_NAME MATCHES "^(Linux|Darwin)$")
    message(FATAL_ERROR "pysl1c3r currently supports Linux and macOS")
endif()
set(SLICER_ENGINE_NATIVE_DIRECTORY "" CACHE PATH "Previously built native libraries and licenses")
set(SLICER_ENGINE_BACKENDS "prusa;orca;dragonfruit" CACHE STRING "Native backends to build")
foreach(engine IN LISTS SLICER_ENGINE_BACKENDS)
    if(NOT engine MATCHES "^(prusa|orca|dragonfruit)$")
        message(FATAL_ERROR "Unknown native backend: ${engine}")
    endif()
endforeach()
if(APPLE AND ("prusa" IN_LIST SLICER_ENGINE_BACKENDS OR "orca" IN_LIST SLICER_ENGINE_BACKENDS))
    install(DIRECTORY src/native/sources/macos DESTINATION pysl1c3r/sources COMPONENT python)
endif()
if(SLICER_ENGINE_NATIVE_DIRECTORY)
    foreach(engine IN LISTS SLICER_ENGINE_BACKENDS)
        if(engine STREQUAL "dragonfruit")
            set(binding "dragonfruit/bindings")
        else()
            set(binding "${engine}_slicer/${engine}")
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
find_package(Python REQUIRED COMPONENTS Interpreter)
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
        if(engine STREQUAL "orca" AND SLICER_ENGINE_ORCA_DEPS_PREFIX)
            list(PREPEND engine_prefix "${SLICER_ENGINE_ORCA_DEPS_PREFIX}")
            list(APPEND engine_dependencies
                "-DEXPAT_INCLUDE_DIR:PATH=${SLICER_ENGINE_ORCA_DEPS_PREFIX}/include"
                "-DEXPAT_LIBRARY:FILEPATH=${SLICER_ENGINE_ORCA_DEPS_PREFIX}/lib/libexpat.a")
            if(APPLE)
                list(APPEND engine_dependencies
                    "-DLIBNOISE_LIBRARY_RELEASE:FILEPATH=${SLICER_ENGINE_ORCA_DEPS_PREFIX}/lib/libnoise.dylib")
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
    if(engine STREQUAL "orca")
        install(DIRECTORY src/native/licenses/orca DESTINATION pysl1c3r/licenses COMPONENT python)
    endif()
endforeach()
if(NOT APPLE)
    configure_file(src/native/core/install_dependencies.cmake.in install_dependencies.cmake @ONLY)
    install(SCRIPT "${CMAKE_CURRENT_BINARY_DIR}/install_dependencies.cmake" COMPONENT python)
endif()
install(FILES LICENSE DESTINATION pysl1c3r/licenses COMPONENT python)
if(build_dragonfruit)
    install(FILES src/native/dragonfruit/core/SOURCES.json
        DESTINATION pysl1c3r/licenses/dragonfruit COMPONENT python)
    install(DIRECTORY src/native/dragonfruit/plugins/
        DESTINATION pysl1c3r/licenses/dragonfruit/plugins COMPONENT python
        FILES_MATCHING PATTERN "LICENSE*")
    install(FILES src/native/dragonfruit/core/lumen/LICENSE-MIT src/native/dragonfruit/core/lumen/LICENSE-APACHE
        DESTINATION pysl1c3r/licenses/dragonfruit/lumen COMPONENT python)
endif()
