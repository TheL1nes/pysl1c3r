cmake_minimum_required(VERSION 3.25)
project(slicer_engine_deps LANGUAGES C CXX)
set(BUILD_SHARED_LIBS OFF)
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
    add_cmake_project(${ARGV})
endfunction()
add_custom_target(dep_Boost)
add_custom_target(dep_GMP)
add_custom_target(dep_MPFR)
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/Eigen/Eigen.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/Draco/Draco.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/CGAL/CGAL.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/EXPAT/EXPAT.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/Assimp/Assimp.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/OpenCV/OpenCV.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/OCCT/OCCT.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/libnoise/libnoise.cmake")
include("${SLICER_ENGINE_ORCA_SOURCE}/deps/GLFW/GLFW.cmake")
