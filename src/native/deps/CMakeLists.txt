cmake_minimum_required(VERSION 3.25)
project(slicer_engine_deps LANGUAGES C CXX)
if(MINGW)
    set(BUILD_SHARED_LIBS ON)
else()
    set(BUILD_SHARED_LIBS OFF)
endif()
set(DEP_MAX_THREADS "$ENV{SLICER_ENGINE_DEPENDENCY_PARALLEL_LEVEL}")
if(NOT DEP_MAX_THREADS)
    set(DEP_MAX_THREADS "$ENV{CMAKE_BUILD_PARALLEL_LEVEL}")
endif()
if(NOT DEP_MAX_THREADS)
    set(DEP_MAX_THREADS 1)
endif()
set(slicer_engine_deps_DEP_INSTALL_PREFIX "${SLICER_ENGINE_DEPS_PREFIX}" CACHE PATH "Dependency installation prefix")
include("${SLICER_ENGINE_PRUSA_SOURCE}/cmake/modules/AddCMakeProject.cmake")
set(DEP_CMAKE_OPTS
    -DCMAKE_POSITION_INDEPENDENT_CODE=ON
    -DCMAKE_OSX_ARCHITECTURES=${CMAKE_OSX_ARCHITECTURES}
    -DCMAKE_OSX_DEPLOYMENT_TARGET=${CMAKE_OSX_DEPLOYMENT_TARGET}
    -DCMAKE_OSX_SYSROOT=${CMAKE_OSX_SYSROOT}
)

# Reuse Orca's pinned definitions with Prusa's builder, which respects DEP_MAX_THREADS.
function(orcaslicer_add_cmake_project)
    if(APPLE AND ARGV0 STREQUAL "OpenCV" AND CMAKE_PREFIX_PATH)
        list(GET CMAKE_PREFIX_PATH 0 prusa_deps_prefix)
        if(EXISTS "${prusa_deps_prefix}/lib/libjpeg.a" AND EXISTS "${prusa_deps_prefix}/lib/libpng.a")
            add_cmake_project(${ARGV}
                CMAKE_ARGS
                    "-DJPEG_INCLUDE_DIR:PATH=${prusa_deps_prefix}/include"
                    "-DJPEG_LIBRARY:FILEPATH=${prusa_deps_prefix}/lib/libjpeg.a"
                    "-DPNG_PNG_INCLUDE_DIR:PATH=${prusa_deps_prefix}/include"
                    "-DPNG_LIBRARY:FILEPATH=${prusa_deps_prefix}/lib/libpng.a")
        else()
            add_cmake_project(${ARGV})
        endif()
    elseif(MINGW AND ARGV0 STREQUAL "libnoise")
        add_cmake_project(${ARGV}
            PATCH_COMMAND sed -i
                -e "s/add_library(libnoise_static STATIC/add_library(libnoise_static SHARED/"
                -e "s/OUTPUT_NAME libnoise_static/OUTPUT_NAME noise/"
                -e "s/ARCHIVE DESTINATION/RUNTIME DESTINATION bin ARCHIVE DESTINATION/" CMakeLists.txt
            CMAKE_ARGS "-DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=ON")
    elseif(APPLE AND ARGV0 STREQUAL "libnoise")
        add_cmake_project(${ARGV}
            PATCH_COMMAND sed -i.bak
                -e "s/add_library(libnoise_static STATIC/add_library(libnoise_static SHARED/"
                -e "s/OUTPUT_NAME libnoise_static/OUTPUT_NAME noise/"
                -e "s/ARCHIVE DESTINATION/LIBRARY DESTINATION/" CMakeLists.txt
            CMAKE_ARGS "-DCMAKE_INSTALL_NAME_DIR:PATH=${SLICER_ENGINE_DEPS_PREFIX}/lib")
    elseif(ARGV0 STREQUAL "OCCT")
        set(occt_install_name)
        if(APPLE)
            set(occt_install_name "-DINSTALL_NAME_DIR=${SLICER_ENGINE_DEPS_PREFIX}/lib/occt")
        endif()
        add_cmake_project(${ARGV}
            CMAKE_ARGS
                "-DBUILD_LIBRARY_TYPE=Shared"
                "-DCMAKE_CXX_FLAGS=-fvisibility-inlines-hidden"
                ${occt_install_name})
    else()
        add_cmake_project(${ARGV})
    endif()
endfunction()
add_custom_target(dep_Boost)
add_custom_target(dep_GMP)
add_custom_target(dep_MPFR)
if(MINGW)
    include(ExternalProject)
    find_program(WINDOWS_OPENSSL_MAKE NAMES make REQUIRED)
    ExternalProject_Add(dep_OpenSSL
        URL https://github.com/openssl/openssl/archive/OpenSSL_1_1_1w.tar.gz
        URL_HASH SHA256=2130e8c2fb3b79d1086186f78e59e8bc8d1a6aedf17ab3907f4cb9ae20918c41
        CONFIGURE_COMMAND ${CMAKE_COMMAND} -E env CC=gcc-posix
            <SOURCE_DIR>/Configure mingw64 shared no-asm
            --cross-compile-prefix=x86_64-w64-mingw32-
            --prefix=${SLICER_ENGINE_DEPS_PREFIX} --libdir=lib
        BUILD_IN_SOURCE ON
        BUILD_COMMAND ${WINDOWS_OPENSSL_MAKE} -j${DEP_MAX_THREADS}
        INSTALL_COMMAND ${WINDOWS_OPENSSL_MAKE} install_sw)
endif()
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/Eigen/Eigen.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/Draco/Draco.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/CGAL/CGAL.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/EXPAT/EXPAT.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/Assimp/Assimp.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/OpenCV/OpenCV.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/OCCT/OCCT.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/libnoise/libnoise.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/GLFW/GLFW.cmake")
