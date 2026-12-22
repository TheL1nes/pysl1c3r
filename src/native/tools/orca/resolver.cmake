execute_process(COMMAND git -C "${SLICER_ENGINE_SOURCE}" rev-parse HEAD
    OUTPUT_VARIABLE ORCA_SOURCE_REVISION OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
add_executable(orca_profile_resolver "${CMAKE_CURRENT_LIST_DIR}/profile_resolver.cpp")
set_target_properties(orca_profile_resolver PROPERTIES MACOSX_BUNDLE OFF)
target_link_libraries(orca_profile_resolver PRIVATE slicer_core)
target_compile_definitions(orca_profile_resolver PRIVATE ORCA_SOURCE_REVISION="${ORCA_SOURCE_REVISION}")
