set(CMAKE_GET_RUNTIME_DEPENDENCIES_PLATFORM windows+pe)
set(CMAKE_GET_RUNTIME_DEPENDENCIES_TOOL objdump)
set(CMAKE_GET_RUNTIME_DEPENDENCIES_COMMAND x86_64-w64-mingw32-objdump)

foreach(engine IN ITEMS prusa_slicer orca_slicer dragonfruit)
    set(directory "${WHEEL_DIRECTORY}/pysl1c3r/engines/${engine}")
    file(GLOB modules "${directory}/*.pyd")
    file(GLOB libraries "${directory}/*.dll")
    if(NOT modules)
        message(FATAL_ERROR "Missing ${engine} binding")
    endif()
    file(GET_RUNTIME_DEPENDENCIES
        MODULES ${modules}
        LIBRARIES ${libraries}
        DIRECTORIES "${directory}"
        PRE_EXCLUDE_REGEXES "^python312[.]dll$" "^api-ms-win-.*"
            "^(advapi32|gdi32|kernel32|secur32|user32|winmm|ws2_32|wsock32|bcrypt|msvcrt|ole32)[.]dll$"
        RESOLVED_DEPENDENCIES_VAR resolved
        UNRESOLVED_DEPENDENCIES_VAR unresolved)
    if(unresolved)
        message(FATAL_ERROR "Unresolved ${engine} dependencies: ${unresolved}")
    endif()
    message(STATUS "${engine} dependencies: ${resolved}")
endforeach()
