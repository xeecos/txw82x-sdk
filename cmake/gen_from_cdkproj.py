#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate a CMake input file from a CDK .cdkproj project.

XuanTie CDK (cdk-make) is the vendor's only supported build driver on Windows,
but the project file already carries everything a build needs. This script pulls
that data out into plain .cmake variables so CMake can drive the same toolchain
without CDK. Only the extraction is automated; the CMake logic lives in
CMakeLists.txt so it stays readable and reviewable.

Usage:
    python cmake/gen_from_cdkproj.py project/txw82xCore/txw82xCore.cdkproj \
        -c FLASH -o cmake/generated/txw82xCore.cmake

What is read from the project file:
  File / VirtualDirectory  -> source list, honouring ExcludeProjConfig (a node
                              excluded for a configuration drops its whole
                              subtree, which is how ohos/mqtt/openssl are kept
                              out of the FLASH build)
  BuildConfigs/BuildConfig -> CPU, minilib, hard float, enhanced LRW, defines,
                              include paths, optimisation, warning level
  .../Asm                  -> the assembler uses a *different* flag set than C
  .../Linker               -> ld script, library order, link directories
  .../User                 -> pre/post build shell scripts

Two link flags are NOT in the project file but are always emitted by cdk-make,
so they are added here with that noted:
  -nostartfiles        crt0 is provided by the SDK's own startup code
  -Wl,--ckmap=<file>   map format expected by the vendor's post-processing tools
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

C_EXTENSIONS = {".c"}
CXX_EXTENSIONS = {".cpp", ".cxx", ".cc"}
ASM_EXTENSIONS = {".S", ".s", ".asm"}

OPT_RE = re.compile(r"\((-O[0-3sg])\)")
DBG_RE = re.compile(r"\((-g[0-9a-z]*)\)")


def text_of(node, path, default=""):
    """Return stripped text of a child path, or default when absent/empty."""
    if node is None:
        return default
    found = node.find(path)
    if found is None or found.text is None:
        return default
    return found.text.strip()


def split_semicolon(value):
    """CDK stores lists as 'a;b;c;' - drop empty items and whitespace."""
    return [item.strip() for item in value.split(";") if item.strip()]


def split_flags(value):
    """Split a flag string honouring simple quoting, then unquote."""
    flags = []
    for token in re.findall(r'(?:[^\s"]+|"[^"]*")+', value or ""):
        flags.append(token.strip('"') if token.startswith('"') else token)
    return flags


def normalise(path, project_dir):
    """Expand $(ProjectPath), make the path absolute and use forward slashes.

    CDK writes paths relative to the project directory and mixes separators.
    Absolute forward-slash paths keep the generated CMake readable and keep
    CMake from re-resolving relative paths against the build directory.
    """
    path = path.strip().replace("\\", "/")
    path = path.replace("$(ProjectPath)", project_dir)
    path = path.replace("${ProjectPath}", project_dir)
    if path in (".", ""):
        return project_dir
    if not os.path.isabs(path):
        path = os.path.join(project_dir, path)
    return os.path.normpath(path).replace("\\", "/")


def collect_sources(node, config, project_dir):
    """Walk the VirtualDirectory tree, skipping subtrees excluded for `config`."""
    sources = []
    for child in node:
        excluded = child.get("ExcludeProjConfig", "")
        if excluded and config in split_semicolon(excluded.replace(",", ";")):
            continue

        if child.tag in ("VirtualDirectory", "Folder"):
            sources.extend(collect_sources(child, config, project_dir))
            continue

        if child.tag != "File":
            continue
        name = child.get("Name", "")
        ext = os.path.splitext(name)[1]
        if ext in C_EXTENSIONS or ext in CXX_EXTENSIONS or ext in ASM_EXTENSIONS:
            sources.append(normalise(name, project_dir))
    return sources


def pick_optimisation(text, default="-O2"):
    match = OPT_RE.search(text or "")
    return match.group(1) if match else default


def pick_debug(text, default="-g"):
    match = DBG_RE.search(text or "")
    return match.group(1) if match else default


def parse(project_file, config):
    tree = ET.parse(project_file)
    root = tree.getroot()
    project_dir = os.path.dirname(os.path.abspath(project_file)).replace("\\", "/")
    name = root.get("Name", os.path.splitext(os.path.basename(project_file))[0])

    build_config = None
    for candidate in root.iter("BuildConfig"):
        if candidate.get("Name") == config:
            build_config = candidate
            break
    if build_config is None:
        raise SystemExit("configuration %r not found in %s" % (config, project_file))

    target = build_config.find("Target")
    compiler = build_config.find("Compiler")
    assembler = build_config.find("Asm")
    linker = build_config.find("Linker")
    user = build_config.find("User")

    cpu = text_of(target, "CPU")
    hard_float = text_of(target, "UseHardFloat", "no") == "yes"
    enhanced_lrw = text_of(target, "UseEnhancedLRW", "no") == "yes"
    minilib = text_of(target, "UseMiniLib", "no")

    # ---- C / C++ ---------------------------------------------------------
    defines = split_semicolon(text_of(compiler, "Define"))
    undefines = split_semicolon(text_of(compiler, "Undefine"))
    includes = [normalise(p, project_dir)
                for p in split_semicolon(text_of(compiler, "IncludePath"))]

    c_options = []
    if cpu:
        c_options.append("-mcpu=" + cpu)
    if hard_float:
        c_options.append("-mhard-float")
    if enhanced_lrw:
        c_options.append("-melrw")
    c_options.append(pick_optimisation(text_of(compiler, "Optim")))
    c_options.append(pick_debug(text_of(compiler, "DebugLevel")))
    if text_of(compiler, "AllWarn", "no") == "yes":
        c_options.append("-Wall")
    if text_of(compiler, "Fstrict", "no") == "yes":
        c_options.append("-fstrict-aliasing")

    other_flags = split_flags(text_of(compiler, "OtherFlags"))
    for flag in other_flags:
        # -I. means "the project directory"; rewrite it so the flag works from
        # any build directory CMake chooses.
        if flag == "-I.":
            includes.append(project_dir)
        elif flag.startswith("-I") and len(flag) > 2:
            includes.append(normalise(flag[2:], project_dir))
        else:
            c_options.append(flag)

    # ---- assembler -------------------------------------------------------
    # .S files get their own defines and flags: CDK does not pass the C ones.
    asm_defines = split_semicolon(text_of(assembler, "Define"))
    asm_includes = [normalise(p, project_dir)
                    for p in split_semicolon(text_of(assembler, "IncludePath"))]
    asm_options = []
    if cpu:
        asm_options.append("-mcpu=" + cpu)
    if hard_float:
        asm_options.append("-mhard-float")
    if enhanced_lrw:
        asm_options.append("-melrw")
    asm_debug = text_of(assembler, "DebugLevel")
    if asm_debug:
        # CDK stores this as "gdwarf2" but emits "-Wa,-gdwarf-2": the dash before
        # the version matters to GNU as, so insert it rather than passing it raw.
        asm_debug = re.sub(r"^(gdwarf)-?(\d)$", r"\1-\2", asm_debug)
        asm_options.append("-Wa,-" + asm_debug)
    for flag in split_flags(text_of(assembler, "OtherFlags")):
        if flag == "-I.":
            asm_includes.append(project_dir)
        elif flag.startswith("-I") and len(flag) > 2:
            asm_includes.append(normalise(flag[2:], project_dir))
        else:
            asm_options.append(flag)

    # ---- linker ----------------------------------------------------------
    ld_script = normalise(text_of(linker, "LDFile"), project_dir) if text_of(linker, "LDFile") else ""
    lib_dirs = [normalise(p, project_dir)
                for p in split_semicolon(text_of(linker, "LibPath"))]
    lib_names = split_semicolon(text_of(linker, "LibName"))

    link_options = []
    if cpu:
        link_options.append("-mcpu=" + cpu)
    if hard_float:
        link_options.append("-mhard-float")
    link_options.append("-nostartfiles")  # see module docstring
    if text_of(linker, "Garbage", "no") == "yes":
        link_options.append("-Wl,--gc-sections")
    if ld_script:
        link_options.append("-T" + ld_script)
    link_options.append("-pipe")
    for flag in split_flags(text_of(linker, "OtherFlags")):
        link_options.append(flag)
    link_options.append("-Wl,--ckmap=%s/Lst/%s.map" % (project_dir, name))

    # ---- pre/post build --------------------------------------------------
    # These are shell scripts in the project directory; cdk-make runs them with
    # the project directory as cwd. $(ProjectPath) is expanded here, the "$<"
    # argument is left for the script itself.
    pre_build = normalise(text_of(user, "BeforeMake/UserProgName"), project_dir) \
        if text_of(user, "BeforeMake/RunUserProg", "no") == "yes" else ""
    post_build = normalise(text_of(user, "AfterMake/UserProgName"), project_dir) \
        if text_of(user, "AfterMake/RunUserProg", "no") == "yes" else ""

    c_sources, asm_sources = [], []
    for source in collect_sources(root, config, project_dir):
        ext = os.path.splitext(source)[1]
        (asm_sources if ext in ASM_EXTENSIONS else c_sources).append(source)

    return {
        "name": name,
        "config": config,
        "project_dir": project_dir,
        "cpu": cpu,
        "minilib": minilib,
        "hard_float": hard_float,
        "enhanced_lrw": enhanced_lrw,
        "c_sources": c_sources,
        "asm_sources": asm_sources,
        "includes": dedupe(includes),
        "asm_includes": dedupe(asm_includes),
        "defines": dedupe(defines),
        "undefines": dedupe(undefines),
        "asm_defines": dedupe(asm_defines),
        "c_options": c_options,
        "asm_options": asm_options,
        "ld_script": ld_script,
        "lib_dirs": dedupe(lib_dirs),
        "lib_names": lib_names,
        "link_options": link_options,
        "pre_build": pre_build,
        "post_build": post_build,
    }


def dedupe(items):
    """De-duplicate while keeping order (CDK repeats -I entries a lot)."""
    seen, out = set(), []
    for item in items:
        key = item.lower() if os.name == "nt" else item
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def emit(target, data, out_file):
    prefix = target.upper()

    def values(key):
        if not data[key]:
            return "    # (empty)"
        return "\n".join('    "%s"' % item for item in data[key])

    lines = [
        "# Generated by cmake/gen_from_cdkproj.py - do not edit.",
        "# Source: %s (%s)" % (data["name"], data["config"]),
        "# Re-generate after adding/removing files in CDK:",
        "#   python cmake/gen_from_cdkproj.py project/%s/%s.cdkproj -c %s -o %s"
        % (data["name"], data["name"], data["config"], os.path.basename(out_file)),
        "",
        'set(%s_NAME "%s")' % (prefix, data["name"]),
        'set(%s_PROJECT_DIR "%s")' % (prefix, data["project_dir"]),
        'set(%s_CPU "%s")' % (prefix, data["cpu"]),
        'set(%s_MINILIB "%s")' % (prefix, data["minilib"]),
        "",
        "set(%s_C_SOURCES" % prefix, values("c_sources"), ")", "",
        "set(%s_ASM_SOURCES" % prefix, values("asm_sources"), ")", "",
        "set(%s_INCLUDES" % prefix, values("includes"), ")", "",
        "set(%s_ASM_INCLUDES" % prefix, values("asm_includes"), ")", "",
        "set(%s_DEFINES" % prefix, values("defines"), ")", "",
        "set(%s_UNDEFINES" % prefix, values("undefines"), ")", "",
        "set(%s_ASM_DEFINES" % prefix, values("asm_defines"), ")", "",
        "set(%s_C_OPTIONS" % prefix, values("c_options"), ")", "",
        "set(%s_ASM_OPTIONS" % prefix, values("asm_options"), ")", "",
        "set(%s_LD_SCRIPT" % prefix, '    "%s"' % data["ld_script"], ")", "",
        "set(%s_LIB_DIRS" % prefix, values("lib_dirs"), ")", "",
        "set(%s_LIB_NAMES" % prefix, values("lib_names"), ")", "",
        "set(%s_LINK_OPTIONS" % prefix, values("link_options"), ")", "",
        "set(%s_PRE_BUILD" % prefix, '    "%s"' % data["pre_build"], ")", "",
        "set(%s_POST_BUILD" % prefix, '    "%s"' % data["post_build"], ")", "",
    ]

    os.makedirs(os.path.dirname(os.path.abspath(out_file)), exist_ok=True)
    with open(out_file, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", help="path to the .cdkproj file")
    parser.add_argument("-c", "--config", default="FLASH", help="build configuration (default: FLASH)")
    parser.add_argument("-o", "--output", required=True, help="output .cmake file")
    args = parser.parse_args()

    data = parse(args.project, args.config)
    target = os.path.splitext(os.path.basename(args.project))[0]
    emit(target, data, args.output)

    print("%s (%s)" % (data["name"], data["config"]))
    print("  C sources   : %d" % len(data["c_sources"]))
    print("  ASM sources : %d" % len(data["asm_sources"]))
    print("  includes    : %d (%d missing on disk)"
          % (len(data["includes"]),
             sum(1 for i in data["includes"] if not os.path.isdir(i))))
    print("  defines     : %d" % len(data["defines"]))
    print("  libs        : %d" % len(data["lib_names"]))
    print("  -> %s" % args.output)


if __name__ == "__main__":
    main()
