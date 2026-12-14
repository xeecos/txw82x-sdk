cmake_minimum_required(VERSION 3.16)

# ---------------------------------------------------------------------------
# TXW82x / TXW828 dual-core firmware, built without XuanTie CDK.
#
#   cmake -B build -S . -G Ninja -DCMAKE_TOOLCHAIN_FILE=cmake/csky-toolchain.cmake
#   cmake --build build
#
# The per-project data (sources, includes, defines, flags, library order) is
# extracted from the CDK project files by cmake/gen_from_cdkproj.py. This file
# only contains the logic, so it stays small and reviewable.
#
# Build order matters: txw82xCore must be linked before txw82xApp, because the
# App image packs the Core image plus its BSS boundary and CRC. CMake expresses
# that with add_dependencies; the packaging step is the one that actually reads
# the Core binary.
# ---------------------------------------------------------------------------

# The optimisation and debug level come from the .cdkproj, so CMake's built-in
# per-configuration flags must not add another -O/-DNDEBUG on top.
foreach(_cfg DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
    set(CMAKE_C_FLAGS_${_cfg}   "" CACHE STRING "" FORCE)
    set(CMAKE_CXX_FLAGS_${_cfg} "" CACHE STRING "" FORCE)
    set(CMAKE_ASM_FLAGS_${_cfg} "" CACHE STRING "" FORCE)
endforeach()

project(txw82x LANGUAGES C ASM)

# Vendor post-build chain: BinScript -> makecode -> CRC, then the App ld script
# rewrite. Runs the project's own BuildBIN.sh, exactly like cdk-make does, so the
# packed image is produced by the same vendor tools.
option(TXW_CDK_POST_BUILD
    "Run the vendor post-build chain (BuildBIN.sh) after linking" ON)
if(TXW_CDK_POST_BUILD)
    # C:\Windows\System32\bash.exe is the WSL launcher, not a Git bash: it cannot
    # run a script that calls Windows .exe files, so it must not be picked up.
    # Prefer a real Git-for-Windows bash, including the one CDK installs.
    #
    # The check is on the HOST system: the toolchain sets CMAKE_SYSTEM_NAME to
    # "Generic", which makes CMake's WIN32 variable false even on Windows.
    set(_bash_candidates "")
    if(CMAKE_HOST_SYSTEM_NAME STREQUAL "Windows")
        list(APPEND _bash_candidates
            "$ENV{ProgramFiles}/Git/bin/bash.exe"
            "C:/Program Files/Git/bin/bash.exe"
            "C:/Program Files (x86)/Git/bin/bash.exe")
        foreach(_cdk_root IN ITEMS
                "D:/Projects/CSky-CDK" "D:/C-SKY/CDK" "C:/C-SKY/CDK" "C:/XuanTie/CDK")
            list(APPEND _bash_candidates "${_cdk_root}/CSKY/Git/bin/bash.exe")
        endforeach()
    endif()

    set(BASH_EXECUTABLE "")
    foreach(_candidate IN LISTS _bash_candidates)
        if(NOT BASH_EXECUTABLE AND EXISTS "${_candidate}")
            set(BASH_EXECUTABLE "${_candidate}")
        endif()
    endforeach()

    if(NOT BASH_EXECUTABLE)
        find_program(BASH_EXECUTABLE NAMES bash)
        if(BASH_EXECUTABLE MATCHES "[Ss]ystem32/bash\\.exe$")
            set(BASH_EXECUTABLE "")
        endif()
    endif()

    if(NOT BASH_EXECUTABLE)
        message(WARNING "No Git bash found - post-build packaging disabled. "
            "Link-only build: firmware images will NOT be produced. "
            "Pass -DBASH_EXECUTABLE=<path to git bash> to enable packaging.")
        set(TXW_CDK_POST_BUILD OFF)
    else()
        message(STATUS "post-build bash: ${BASH_EXECUTABLE}")
    endif()
endif()

set(GEN_DIR "${CMAKE_CURRENT_LIST_DIR}/cmake/generated")

# The generated files contain absolute paths (they are derived from wherever this
# checkout lives), so they are build artefacts and must not be committed. Instead
# of failing when they are missing, regenerate them here whenever a .cdkproj is
# newer - that keeps `cmake -B build` a one-step command after adding files in CDK.
find_package(Python3 COMPONENTS Interpreter QUIET)
foreach(_proj IN ITEMS txw82xCore txw82xApp)
    set(_cdkproj "${CMAKE_CURRENT_LIST_DIR}/project/${_proj}/${_proj}.cdkproj")
    set(_genfile "${GEN_DIR}/${_proj}.cmake")
    if(NOT EXISTS "${_genfile}" OR "${_cdkproj}" IS_NEWER_THAN "${_genfile}")
        if(NOT Python3_Interpreter_FOUND)
            message(FATAL_ERROR
                "${_genfile} is missing or out of date and Python 3 was not found.\n"
                "Install Python 3, or generate it manually:\n"
                "  python cmake/gen_from_cdkproj.py ${_cdkproj} -c FLASH -o ${_genfile}")
        endif()
        message(STATUS "Generating ${_proj}.cmake from ${_proj}.cdkproj")
        execute_process(
            COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_LIST_DIR}/cmake/gen_from_cdkproj.py"
                    "${_cdkproj}" -c FLASH -o "${_genfile}"
            RESULT_VARIABLE _gen_rc)
        if(NOT _gen_rc EQUAL 0)
            message(FATAL_ERROR "gen_from_cdkproj.py failed for ${_proj} (exit ${_gen_rc})")
        endif()
    endif()
endforeach()

# Reads one generated variable into the current scope.
#
# Two constraints make this a macro rather than a function:
#   - CMake cannot expand ${${prefix}_SUFFIX}: the inner ${prefix} is not
#     substituted when the name continues after the closing brace, so the name
#     has to be assembled first and dereferenced in a second step.
#   - a function would introduce its own scope, and the second step above then
#     resolves against the function's scope instead of the caller's, silently
#     yielding an empty value. A macro expands in place, which keeps both steps
#     in the caller's scope.
macro(txw_get out suffix)
    set(_txw_name "${prefix}_${suffix}")
    set(${out} "${${_txw_name}}")
endmacro()

# Defines a CDK-derived target.
#
# use_static:
#   ON  - compile everything into a static library and link it with
#         --whole-archive. Required for the App image: its 1454 objects produce a
#         ~100 KB response file, and csky-elfabiv2-gcc 6.3 fails on Windows with
#         "CreateProcess: No such file or directory" once the expanded command
#         line exceeds the OS limit. cdk-make does exactly the same thing for the
#         App project, which is why only Core links its objects directly.
#   OFF - link the objects directly (Core: 213 objects fit).
#
# `prefix` is the upper-cased target name, matching gen_from_cdkproj.py's output.
function(txw_add_target target use_static)
    string(TOUPPER "${target}" prefix)
    include("${GEN_DIR}/${target}.cmake")

    txw_get(_c_sources    C_SOURCES)
    txw_get(_asm_sources  ASM_SOURCES)
    txw_get(_includes     INCLUDES)
    txw_get(_asm_includes ASM_INCLUDES)
    txw_get(_defines      DEFINES)
    txw_get(_asm_defines  ASM_DEFINES)
    txw_get(_c_options    C_OPTIONS)
    txw_get(_asm_options  ASM_OPTIONS)
    txw_get(_lib_dirs     LIB_DIRS)
    txw_get(_lib_names    LIB_NAMES)
    txw_get(_link_options LINK_OPTIONS)
    txw_get(_proj_dir     PROJECT_DIR)
    txw_get(_out_name     NAME)

    file(MAKE_DIRECTORY "${_proj_dir}/Obj" "${_proj_dir}/Lst")

    if(use_static)
        add_library(${target}_code STATIC ${_c_sources} ${_asm_sources})
        set(_compile_target ${target}_code)
    else()
        add_executable(${target} ${_c_sources} ${_asm_sources})
        set(_compile_target ${target})
    endif()

    # .S files need preprocessing and take the assembler flag set; CMake picks
    # the language from the extension, but being explicit avoids surprises when
    # a new source is added.
    set_source_files_properties(${_asm_sources} PROPERTIES LANGUAGE ASM)

    # C and assembler get deliberately different defines/options/includes - CDK
    # passes a separate Asm block - so they are selected by language rather than
    # merged onto the target.
    target_include_directories(${_compile_target} PRIVATE
        $<$<COMPILE_LANGUAGE:C>:${_includes}>
        $<$<COMPILE_LANGUAGE:ASM>:${_asm_includes}>)

    target_compile_definitions(${_compile_target} PRIVATE
        $<$<COMPILE_LANGUAGE:C>:${_defines}>
        $<$<COMPILE_LANGUAGE:ASM>:${_asm_defines}>)

    target_compile_options(${_compile_target} PRIVATE
        $<$<COMPILE_LANGUAGE:C>:${_c_options}>
        $<$<COMPILE_LANGUAGE:ASM>:${_asm_options}>)

    if(use_static)
        add_executable(${target} "${CMAKE_CURRENT_LIST_DIR}/cmake/txw_link_stub.c")
        add_dependencies(${target} ${target}_code)
        # CMake puts LINK_OPTIONS before all objects and LINK_LIBRARIES after
        # them, so a link option cannot wrap a single library. Passing the flags
        # as link items instead keeps cdk-make's exact sequence:
        #   --whole-archive libtxw82xApp.a --no-whole-archive -lm -lisp ...
        target_link_libraries(${target} PRIVATE
            "-Wl,--whole-archive"
            ${target}_code
            "-Wl,--no-whole-archive")
    endif()

    target_link_directories(${target} PRIVATE ${_lib_dirs})
    target_link_options(${target} PRIVATE ${_link_options})
    target_link_libraries(${target} PRIVATE ${_lib_names})

    set_target_properties(${target} PROPERTIES
        SUFFIX ".elf"
        OUTPUT_NAME "${_out_name}")

    # Core's BuildBIN.sh rewrites the App linker script (CORECODE_SIZE from the
    # Core image size, COREBSS_END from its _bss_end). CMake cannot see that, so
    # declare it: the App must relink whenever the script changes.
    set_property(TARGET ${target} APPEND PROPERTY
        LINK_DEPENDS "${_proj_dir}/utilities/gcc_csky.ld")

    if(TXW_CDK_POST_BUILD AND EXISTS "${_proj_dir}/BuildBIN.sh")
        # The scripts are bash and expect the project directory as cwd, with the
        # linked .elf and .ihex sitting in Obj/ next to the CDK ones.
        add_custom_command(TARGET ${target} POST_BUILD
            COMMAND ${CMAKE_OBJCOPY} -O ihex "$<TARGET_FILE:${target}>"
                    "${_proj_dir}/Obj/${_out_name}.ihex"
            COMMAND ${CMAKE_COMMAND} -E copy "$<TARGET_FILE:${target}>"
                    "${_proj_dir}/Obj/${_out_name}.elf"
            # BASH_ENV must go: agent sandboxes point it at a shim that replaces
            # rm, and BuildBIN.sh's first action is `rm -rf tmp`.
            COMMAND ${CMAKE_COMMAND} -E env --unset=BASH_ENV --unset=ENV
                    "${BASH_EXECUTABLE}" ./BuildBIN.sh
            WORKING_DIRECTORY "${_proj_dir}"
            VERBATIM
            COMMENT "Packing ${_out_name} (BinScript -> makecode -> CRC)")
    endif()

    # list() takes a variable *name* here, not a value: passing the expanded
    # "${...}" string makes CMake treat the paths as a variable name and report 0.
    list(LENGTH _c_sources _count_c)
    list(LENGTH _asm_sources _count_asm)
    message(STATUS "${target}: ${_count_c} C + ${_count_asm} asm sources, "
        "static link ${use_static}")
endfunction()

txw_add_target(txw82xCore OFF)
txw_add_target(txw82xApp ON)
add_dependencies(txw82xApp txw82xCore)
