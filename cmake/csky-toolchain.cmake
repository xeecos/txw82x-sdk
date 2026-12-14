# CMake toolchain for TXW828 / TXW82x (C-SKY CK804D / CK804DF).
#
#   cmake -B build/core -G Ninja -DCMAKE_TOOLCHAIN_FILE=cmake/csky-toolchain.cmake
#
# The compiler must be a csky-elfabiv2 GCC (Xuantie-800 Tools V3.10.33 ships
# with this SDK). CMake needs no knowledge of the C-SKY architecture: it only
# drives the cross compiler, so a Generic system with an explicit compiler path
# is enough.
#
# CMake can find the toolchain in three places, in order:
#   1. -DCSKY_TOOLCHAIN=<dir>
#   2. the CSKY_TOOLCHAIN environment variable (set by env.ps1 / env.cmd)
#   3. the toolchain bundled in this repository (txw_tools/csky-elfabiv2)

set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR csky)

if(NOT CSKY_TOOLCHAIN)
    if(DEFINED ENV{CSKY_TOOLCHAIN} AND EXISTS "$ENV{CSKY_TOOLCHAIN}/bin")
        set(CSKY_TOOLCHAIN "$ENV{CSKY_TOOLCHAIN}")
    else()
        get_filename_component(_sdk_root "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
        set(_bundled "${_sdk_root}/txw_tools/csky-elfabiv2")
        if(EXISTS "${_bundled}/bin")
            set(CSKY_TOOLCHAIN "${_bundled}")
        endif()
    endif()
endif()

if(NOT CSKY_TOOLCHAIN OR NOT EXISTS "${CSKY_TOOLCHAIN}/bin")
    message(FATAL_ERROR
        "C-SKY toolchain not found.\n"
        "  Pass -DCSKY_TOOLCHAIN=<dir> containing bin/csky-elfabiv2-gcc.exe,\n"
        "  or run . .\\env.ps1 first so CSKY_TOOLCHAIN is set.")
endif()

message(STATUS "CSKY toolchain: ${CSKY_TOOLCHAIN}")
file(TO_CMAKE_PATH "${CSKY_TOOLCHAIN}" CSKY_TOOLCHAIN)

set(_bin "${CSKY_TOOLCHAIN}/bin")
set(CMAKE_C_COMPILER   "${_bin}/csky-elfabiv2-gcc.exe")
set(CMAKE_CXX_COMPILER "${_bin}/csky-elfabiv2-g++.exe")
set(CMAKE_ASM_COMPILER "${_bin}/csky-elfabiv2-gcc.exe")
set(CMAKE_AR           "${_bin}/csky-elfabiv2-ar.exe")
set(CMAKE_RANLIB       "${_bin}/csky-elfabiv2-ranlib.exe")
set(CMAKE_OBJCOPY      "${_bin}/csky-elfabiv2-objcopy.exe")
set(CMAKE_OBJDUMP      "${_bin}/csky-elfabiv2-objdump.exe")
set(CMAKE_SIZE         "${_bin}/csky-elfabiv2-size.exe")

# Bare-metal: there is no crt0 for CMake's compiler probe to link against, so
# every try_compile would fail with "undefined reference to _start". Building the
# probe as a static library skips linking entirely and is the documented way to
# use CMake for cross-compiling to a target with no OS.
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

# Do not let CMake pick up host headers/libraries.
set(CMAKE_FIND_ROOT_PATH "${CSKY_TOOLCHAIN}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

# Keep CMake from injecting host-default flags; the per-project options generated
# from the .cdkproj file are the single source of truth for what the compiler sees.
set(CMAKE_C_FLAGS_INIT   "")
set(CMAKE_CXX_FLAGS_INIT "")
set(CMAKE_ASM_FLAGS_INIT "")
