# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
#
# The CMake form of the reference toolchain rule (.instructions/reference-toolchain.md). Template-owned,
# synchronized verbatim with reference_toolchain.json and reference_tools.py beside it; never edited or copied
# by hand. Usable from a toolchain file, a project and a `cmake -P` script (CMake 3.19 or later).
#
# Root: COMSECT1_REFERENCE_TOOLS when set (an absolute existing directory; a bad value is an error and never
# falls through), else the nearest ancestor of the repository root holding 00_reference/tools/.
# A bundle kind (native_c, cross_c, host_c) is <root>/<bundle>/ with its provenance file; a vendor kind
# (iar_ewarm, vectorcast, flutter, arm_gnu) is the entry of <root>/vendor_installs.json. Nothing else is searched: no PATH, no
# LLVM_HOME, no Android NDK, no vendor or per-product variable, no default install path. A version difference
# is printed and recorded, never refused; a missing pin entry, root, bundle, registry entry or member is fatal.
#
#   comsect1_reference_bundle(<kind> <out_dir> <out_version>)
#   comsect1_reference_bundle_member(<kind> <relative member> <out_path>)   e.g. native_c bin/clang-format.exe
#   comsect1_reference_vendor(<kind> <out_path> <out_version>)
#   comsect1_reference_vendor_member(<kind> <member name> <out_path>)       e.g. iar_ewarm iccarm
#
# Every resolution appends "<kind>|<version>|<path>|<root source>" to the global property
# COMSECT1_REFERENCE_RECORD and prints it, for the run record of the calling build.
include_guard(GLOBAL)
if(CMAKE_VERSION VERSION_LESS 3.19)
    message(FATAL_ERROR "reference_toolchain.cmake needs CMake 3.19 or later (string(JSON)); this is ${CMAKE_VERSION}.")
endif()

set(COMSECT1_REFERENCE_PIN_FILE "${CMAKE_CURRENT_LIST_DIR}/reference_toolchain.json")
get_filename_component(COMSECT1_REFERENCE_REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)

function(_comsect1_reference_pin out_text)
    if(NOT EXISTS "${COMSECT1_REFERENCE_PIN_FILE}")
        message(FATAL_ERROR "Reference toolchain pin ${COMSECT1_REFERENCE_PIN_FILE} is absent. Next step: "
                            "synchronize the maintainer tools from the template.")
    endif()
    file(READ "${COMSECT1_REFERENCE_PIN_FILE}" _text)
    set(${out_text} "${_text}" PARENT_SCOPE)
endfunction()

function(_comsect1_reference_record kind version path source)
    set_property(GLOBAL APPEND PROPERTY COMSECT1_REFERENCE_RECORD "${kind}|${version}|${path}|${source}")
    message(STATUS "Reference toolchain: ${kind} ${version} at ${path} (root from ${source})")
endfunction()

function(comsect1_reference_root out_root out_source)
    if(DEFINED ENV{COMSECT1_REFERENCE_TOOLS})
        file(TO_CMAKE_PATH "$ENV{COMSECT1_REFERENCE_TOOLS}" _root)
        if(NOT IS_ABSOLUTE "${_root}" OR NOT IS_DIRECTORY "${_root}")
            message(FATAL_ERROR "COMSECT1_REFERENCE_TOOLS='${_root}' is not an absolute existing directory. "
                                "Next step: correct or unset it (unset, the root is the nearest "
                                "00_reference/tools ancestor of the checkout).")
        endif()
        set(_source "variable COMSECT1_REFERENCE_TOOLS")
    else()
        file(REAL_PATH "${COMSECT1_REFERENCE_REPO_ROOT}" _dir)
        set(_root "")
        set(_searched "")
        set(_walking 1)
        while(_walking)
            list(APPEND _searched "${_dir}/00_reference/tools")
            if(IS_DIRECTORY "${_dir}/00_reference/tools")
                set(_root "${_dir}/00_reference/tools")
                set(_walking 0)
            else()
                get_filename_component(_parent "${_dir}" DIRECTORY)
                if("${_parent}" STREQUAL "${_dir}" OR "${_parent}" STREQUAL "")
                    set(_walking 0)
                else()
                    set(_dir "${_parent}")
                endif()
            endif()
        endwhile()
        if(NOT _root)
            list(JOIN _searched "; " _searched_text)
            message(FATAL_ERROR "No reference tools root: COMSECT1_REFERENCE_TOOLS is unset and no ancestor of "
                                "${COMSECT1_REFERENCE_REPO_ROOT} holds 00_reference/tools (searched "
                                "${_searched_text}). Next step: work in the canonical checkout layout or set "
                                "COMSECT1_REFERENCE_TOOLS.")
        endif()
        set(_source "layout ancestor ${_dir}")
    endif()
    set(${out_root} "${_root}" PARENT_SCOPE)
    set(${out_source} "${_source}" PARENT_SCOPE)
endfunction()

function(_comsect1_reference_bundle_select kind out_dir out_version out_source)
    if(NOT kind MATCHES "^(native_c|cross_c|host_c)$")
        message(FATAL_ERROR "Unknown reference bundle kind '${kind}' (bundle kinds: native_c, cross_c, host_c).")
    endif()
    _comsect1_reference_pin(_pin)
    string(JSON _bundle ERROR_VARIABLE _err_bundle GET "${_pin}" ${kind} bundle)
    string(JSON _version ERROR_VARIABLE _err_version GET "${_pin}" ${kind} version)
    string(JSON _provenance ERROR_VARIABLE _err_provenance GET "${_pin}" ${kind} provenance)
    if(_err_bundle OR _err_version OR _err_provenance)
        message(FATAL_ERROR "Reference toolchain pin ${COMSECT1_REFERENCE_PIN_FILE} has no complete ${kind} entry "
                            "(bundle, version, provenance). Next step: synchronize the maintainer tools.")
    endif()
    comsect1_reference_root(_root _source)
    set(_dir "${_root}/${_bundle}")
    if(NOT EXISTS "${_dir}/${_provenance}")
        message(FATAL_ERROR "Pinned ${kind} bundle ${_bundle} is absent: ${_dir} has no ${_provenance} (root from "
                            "${_source}). Next step: build the bundle from its recorded source with the reference "
                            "bundle procedure, or select the reference tools root that holds it.")
    endif()
    set(${out_dir} "${_dir}" PARENT_SCOPE)
    set(${out_version} "${_version}" PARENT_SCOPE)
    set(${out_source} "${_source}" PARENT_SCOPE)
endfunction()

function(comsect1_reference_bundle kind out_dir out_version)
    _comsect1_reference_bundle_select(${kind} _dir _version _source)
    _comsect1_reference_record(${kind} "${_version}" "${_dir}" "${_source}")
    set(${out_dir} "${_dir}" PARENT_SCOPE)
    set(${out_version} "${_version}" PARENT_SCOPE)
endfunction()

function(comsect1_reference_bundle_member kind member out_path)
    _comsect1_reference_bundle_select(${kind} _dir _version _source)
    if(member MATCHES "(^|/)\\.\\.?(/|$)" OR IS_ABSOLUTE "${member}")
        message(FATAL_ERROR "Bundle member '${member}' must be a relative path of plain names.")
    endif()
    set(_path "${_dir}/${member}")
    if(NOT EXISTS "${_path}")
        message(FATAL_ERROR "Pinned ${kind} bundle ${_dir} has no ${member} (root from ${_source}). Next step: "
                            "extract it from the bundle's recorded source and record it in its provenance file.")
    endif()
    _comsect1_reference_record(${kind} "${_version}" "${_path}" "${_source}")
    set(${out_path} "${_path}" PARENT_SCOPE)
endfunction()

function(_comsect1_reference_vendor_select kind out_entry out_path out_version out_registry)
    if(NOT kind MATCHES "^(iar_ewarm|vectorcast|flutter|arm_gnu)$")
        message(FATAL_ERROR "Unknown vendor kind '${kind}' (vendor kinds: iar_ewarm, vectorcast, flutter, arm_gnu).")
    endif()
    _comsect1_reference_pin(_pin)
    string(JSON _pinned ERROR_VARIABLE _err_pin GET "${_pin}" vendor ${kind} version)
    if(_err_pin)
        message(FATAL_ERROR "Reference toolchain pin ${COMSECT1_REFERENCE_PIN_FILE} has no vendor.${kind}.version. "
                            "Next step: synchronize the maintainer tools.")
    endif()
    comsect1_reference_root(_root _source)
    set(_registry "${_root}/vendor_installs.json")
    set(_next "Next step: register the install as ${kind} in ${_registry} ({path, version, members, verify}).")
    if(NOT EXISTS "${_registry}")
        message(FATAL_ERROR "No vendor install registry ${_registry} (root from ${_source}). ${_next}")
    endif()
    file(READ "${_registry}" _text)
    string(JSON _entry ERROR_VARIABLE _err_entry GET "${_text}" ${kind})
    string(JSON _path ERROR_VARIABLE _err_path GET "${_text}" ${kind} path)
    string(JSON _version ERROR_VARIABLE _err_version GET "${_text}" ${kind} version)
    if(_err_entry OR _err_path OR _err_version)
        message(FATAL_ERROR "Vendor install registry ${_registry} has no complete ${kind} entry. ${_next}")
    endif()
    file(TO_CMAKE_PATH "${_path}" _path)
    if(NOT IS_ABSOLUTE "${_path}" OR NOT IS_DIRECTORY "${_path}")
        message(FATAL_ERROR "Vendor install ${kind} path '${_path}' in ${_registry} is not an absolute existing "
                            "directory. ${_next}")
    endif()
    if(NOT _version STREQUAL _pinned)
        message(WARNING "Vendor install ${kind} is registered as ${_version}; the pin names ${_pinned}. Recorded, "
                        "not refused.")
    endif()
    set(${out_entry} "${_entry}" PARENT_SCOPE)
    set(${out_path} "${_path}" PARENT_SCOPE)
    set(${out_version} "${_version}" PARENT_SCOPE)
    set(${out_registry} "${_registry} (root from ${_source})" PARENT_SCOPE)
endfunction()

function(comsect1_reference_vendor kind out_path out_version)
    _comsect1_reference_vendor_select(${kind} _entry _path _version _registry)
    _comsect1_reference_record(${kind} "${_version}" "${_path}" "registry ${_registry}")
    set(${out_path} "${_path}" PARENT_SCOPE)
    set(${out_version} "${_version}" PARENT_SCOPE)
endfunction()

function(comsect1_reference_vendor_member kind name out_path)
    _comsect1_reference_vendor_select(${kind} _entry _path _version _registry)
    string(JSON _member ERROR_VARIABLE _err_member GET "${_entry}" members ${name})
    if(_err_member)
        message(FATAL_ERROR "Vendor install ${kind} registers no member '${name}' in ${_registry}. Next step: add "
                            "it to the entry's members.")
    endif()
    if(_member MATCHES "(^|/)\\.\\.?(/|$)" OR IS_ABSOLUTE "${_member}")
        message(FATAL_ERROR "Vendor install ${kind} member '${name}' must be a relative path of plain names.")
    endif()
    set(_full "${_path}/${_member}")
    if(NOT EXISTS "${_full}")
        message(FATAL_ERROR "Vendor install ${kind} member ${name} is absent at ${_full} (${_registry}). Next step: "
                            "correct the entry or the install.")
    endif()
    _comsect1_reference_record(${kind} "${_version}" "${_full}" "registry ${_registry}")
    set(${out_path} "${_full}" PARENT_SCOPE)
endfunction()
