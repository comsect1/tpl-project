# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""The reference toolchain pin and the one rule that locates every tool it names (Python standard library only).

`reference_toolchain.json` beside this module is the single pin record of the
tools every repository uses; it is template-owned and reaches each repository
through the maintainer-tools synchronization, never by hand. The CMake form of
the same rule is `reference_toolchain.cmake` beside it.

The reference tools root is found by one rule, in this order:

1. `COMSECT1_REFERENCE_TOOLS`, when set: it must be an absolute directory. A set
   but unusable value is an error; it never falls through to the layout.
2. Otherwise the canonical checkout layout: the nearest ancestor of the
   repository root that holds `00_reference/tools/`, whatever the depth of
   the checkout.

A tool kind resolves in one of two forms and nothing else is searched (no
`LLVM_HOME`, no Android NDK, no PATH, no vendor or per-product variable, no
default install path):

- a bundle kind (`native_c`, `cross_c`, `host_c`) is the directory
  `<root>/<bundle>/` holding the pinned provenance file;
- a vendor kind (`iar_ewarm`, `vectorcast`, `flutter`, `arm_gnu`) is the entry of the
  machine-local registry `<root>/vendor_installs.json`; the pin names only the
  required version.

Digests and versions are recorded in the result (`provenance_sha256_recorded`,
`version_registered` beside the pinned values), never a condition here. The
Python entry records the expected minor version beside the running one.

    python -I -B 20_ops/tools/comsect1_maint/reference_tools.py <kind>

prints the resolution record of one kind as JSON (exit 0), or the error and a
next step (exit 1), for scripts that are not Python or CMake.
"""

import json
import os
import platform
import re
import sys
from pathlib import Path

PIN_FILE = Path(__file__).resolve().parent / "reference_toolchain.json"
PIN_SCHEMA = "comsect1.reference_toolchain_pin.v1"
REGISTRY_FILE = "vendor_installs.json"
REGISTRY_SCHEMA = "comsect1.vendor_install_registry.v1"
ROOT_VARIABLE = "COMSECT1_REFERENCE_TOOLS"
LAYOUT_ANCHOR = ("00_reference", "tools")
TOOLCHAIN_KEYS = ("toolchain", "version", "bundle", "release_tag", "archive_name", "archive_sha256",
                  "provenance", "provenance_sha256")
BUNDLE_KEYS = {
    "native_c": TOOLCHAIN_KEYS,
    "cross_c": TOOLCHAIN_KEYS,
    "host_c": ("toolchain", "version", "bundle", "distribution", "package", "provenance", "provenance_sha256"),
}
BUNDLE_DIGEST_KEYS = ("archive_sha256", "provenance_sha256")
VENDOR_KINDS = ("iar_ewarm", "vectorcast", "flutter", "arm_gnu")
OPTIONAL_PIN_KEYS = ("cross_c", "host_c", "python", "vendor")
SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
NAME_PATTERN = re.compile(r"[A-Za-z0-9_.+-]+")
MINOR_PATTERN = re.compile(r"[0-9]+\.[0-9]+")
MEMBER_PATTERN = re.compile(r"[A-Za-z0-9_.+-]+(/[A-Za-z0-9_.+-]+)*")


class ReferenceToolsError(Exception):
    """The pin is unusable or a pinned tool cannot be located; the message names paths and a next step."""


def _require(condition, message):
    if not condition:
        raise ReferenceToolsError(message)


def _plain_member(value):
    return isinstance(value, str) and MEMBER_PATTERN.fullmatch(value) is not None and \
        all(part not in (".", "..") for part in value.split("/"))


def _check_bundle_entry(kind, entry):
    keys = BUNDLE_KEYS[kind]
    _require(isinstance(entry, dict) and set(entry) == set(keys),
             "reference toolchain pin %s must have exactly the members %s" % (kind, ", ".join(keys)))
    for key in keys:
        _require(isinstance(entry[key], str) and entry[key], "reference toolchain pin %s.%s is empty" % (kind, key))
    for key in ("bundle", "provenance"):
        _require(NAME_PATTERN.fullmatch(entry[key]) is not None and entry[key] not in (".", ".."),
                 "reference toolchain pin %s.%s must be one plain name" % (kind, key))
    for key in BUNDLE_DIGEST_KEYS:
        if key in entry:
            _require(SHA256_PATTERN.fullmatch(entry[key]) is not None,
                     "reference toolchain pin %s.%s must be 64 lowercase hex digits" % (kind, key))


def load_pin(path):
    """The validated pin record: {"schema", "native_c"} and optionally "host_c", "python", "vendor"."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        record = json.loads(text)
    except (OSError, ValueError) as error:
        raise ReferenceToolsError("reference toolchain pin %s unreadable: %s" % (path, error)) from error
    _require(isinstance(record, dict) and {"schema", "native_c"} <= set(record)
             and set(record) <= {"schema", "native_c", *OPTIONAL_PIN_KEYS} and record["schema"] == PIN_SCHEMA,
             "reference toolchain pin %s must be {schema: %s, native_c[, %s]}"
             % (path, PIN_SCHEMA, ", ".join(OPTIONAL_PIN_KEYS)))
    for kind in BUNDLE_KEYS:
        if kind in record:
            _check_bundle_entry(kind, record[kind])
    if "python" in record:
        entry = record["python"]
        _require(isinstance(entry, dict) and set(entry) == {"version"} and isinstance(entry["version"], str)
                 and MINOR_PATTERN.fullmatch(entry["version"]) is not None,
                 "reference toolchain pin python must be {version: <major>.<minor>}")
    if "vendor" in record:
        vendor = record["vendor"]
        _require(isinstance(vendor, dict) and set(vendor) <= set(VENDOR_KINDS),
                 "reference toolchain pin vendor may name only %s" % ", ".join(VENDOR_KINDS))
        for kind, entry in vendor.items():
            _require(isinstance(entry, dict) and set(entry) == {"version"} and isinstance(entry["version"], str)
                     and entry["version"], "reference toolchain pin vendor.%s must be {version}" % kind)
    return record


def resolve_root(repo_root, environ=None):
    """(reference tools root Path, how it was found): the variable, else the nearest layout ancestor."""
    environ = os.environ if environ is None else environ
    value = environ.get(ROOT_VARIABLE)
    if value is not None:
        _require(os.path.isabs(value) and Path(value).is_dir(),
                 "%s=%r is not an absolute existing directory. Next step: correct or unset it "
                 "(unset, the root is the nearest %s ancestor of the checkout)."
                 % (ROOT_VARIABLE, value, "/".join(LAYOUT_ANCHOR)))
        return Path(value), "variable %s" % ROOT_VARIABLE
    start = Path(repo_root).resolve()
    searched = []
    for ancestor in (start, *start.parents):
        candidate = ancestor.joinpath(*LAYOUT_ANCHOR)
        searched.append(str(candidate))
        if candidate.is_dir():
            return candidate, "layout ancestor %s" % ancestor
    raise ReferenceToolsError("no reference tools root: %s is unset and no ancestor of %s holds %s (searched %s). "
                              "Next step: work in the canonical checkout layout or set %s to the absolute "
                              "reference tools directory."
                              % (ROOT_VARIABLE, start, "/".join(LAYOUT_ANCHOR), "; ".join(searched), ROOT_VARIABLE))


def _pin(pin_path):
    pin_path = PIN_FILE if pin_path is None else Path(pin_path)
    return pin_path, load_pin(pin_path)


def bundle_toolchain(kind, repo_root, environ=None, pin_path=None):
    """The pinned bundle of a bundle kind: its directory, provenance path, recorded digest and how it was found."""
    _require(kind in BUNDLE_KEYS, "unknown bundle kind %r (bundle kinds: %s)" % (kind, ", ".join(BUNDLE_KEYS)))
    pin_path, record = _pin(pin_path)
    _require(kind in record, "reference toolchain pin %s has no %s entry. Next step: synchronize the maintainer "
                             "tools from the template." % (pin_path, kind))
    entry = record[kind]
    root, source = resolve_root(repo_root, environ)
    bundle = root / entry["bundle"]
    provenance = bundle / entry["provenance"]
    origin = ("the official archive %s (SHA-256 %s)" % (entry["archive_name"], entry["archive_sha256"])
              if "archive_name" in entry else "the signed %s package %s" % (entry["distribution"], entry["package"]))
    _require(provenance.is_file(),
             "pinned toolchain %s %s is absent: %s has no %s (root from %s). Next step: build the bundle %s "
             "from %s with the reference bundle procedure, or select the reference tools root that holds it."
             % (entry["toolchain"], entry["version"], bundle, entry["provenance"], source, entry["bundle"], origin))
    return {"kind": kind, "bundle_dir": bundle, "manifest": provenance, "manifest_sha256": entry["provenance_sha256"],
            "pin": dict(entry), "pin_path": str(pin_path), "reference_tools_root": str(root), "root_source": source}


def native_c_toolchain(repo_root, environ=None, pin_path=None):
    """The pinned native C toolchain selection: provenance path, recorded digest and how it was found."""
    return bundle_toolchain("native_c", repo_root, environ, pin_path)


def bundle_member(selection, member):
    """`<bundle>/<member>` of a bundle selection; an absent member fails closed naming the bundle."""
    _require(_plain_member(member), "bundle member %r must be a relative path of plain names" % member)
    path = selection["bundle_dir"] / member
    _require(path.is_file(), "pinned bundle %s has no %s (root from %s). Next step: extract it from the bundle's "
                             "recorded source and record it in %s."
             % (selection["pin"]["bundle"], member, selection["root_source"], selection["manifest"].name))
    return path


def host_c_toolchain(repo_root, environ=None, pin_path=None):
    """The pinned host C toolchain: the bundle selection plus its compiler and bin directory from the provenance."""
    selection = bundle_toolchain("host_c", repo_root, environ, pin_path)
    try:
        provenance = json.loads(selection["manifest"].read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReferenceToolsError("host C provenance %s unreadable: %s" % (selection["manifest"], error)) from error
    _require(isinstance(provenance, dict) and _plain_member(provenance.get("compiler"))
             and _plain_member(provenance.get("bin_dir")),
             "host C provenance %s must name compiler and bin_dir" % selection["manifest"])
    selection["compiler"] = bundle_member(selection, provenance["compiler"])
    selection["bin_dir"] = selection["bundle_dir"] / provenance["bin_dir"]
    return selection


def vendor_install(kind, repo_root, environ=None, pin_path=None):
    """A registered vendor install: path, pinned and registered version, members and how the root was found.

    A version difference is recorded (`version_match`), never refused; a missing registry, entry or path fails
    closed with a next step.
    """
    _require(kind in VENDOR_KINDS, "unknown vendor kind %r (vendor kinds: %s)" % (kind, ", ".join(VENDOR_KINDS)))
    pin_path, record = _pin(pin_path)
    pinned = record.get("vendor", {}).get(kind)
    _require(pinned is not None, "reference toolchain pin %s has no vendor.%s entry. Next step: synchronize the "
                                 "maintainer tools from the template." % (pin_path, kind))
    root, source = resolve_root(repo_root, environ)
    registry_path = root / REGISTRY_FILE
    next_step = ("Next step: register the install as %s in %s ({path, version, members, verify}) on this machine."
                 % (kind, registry_path))
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ReferenceToolsError("no vendor install registry %s (root from %s). %s"
                                  % (registry_path, source, next_step)) from error
    except (OSError, ValueError) as error:
        raise ReferenceToolsError("vendor install registry %s unreadable: %s" % (registry_path, error)) from error
    _require(isinstance(registry, dict) and registry.get("schema") == REGISTRY_SCHEMA,
             "vendor install registry %s must have schema %s" % (registry_path, REGISTRY_SCHEMA))
    entry = registry.get(kind)
    _require(isinstance(entry, dict), "vendor install registry %s has no %s entry. %s" % (registry_path, kind, next_step))
    path = entry.get("path")
    _require(isinstance(path, str) and os.path.isabs(path) and Path(path).is_dir(),
             "vendor install %s path %r in %s is not an absolute existing directory. %s"
             % (kind, path, registry_path, next_step))
    members = entry.get("members", {})
    _require(isinstance(members, dict) and all(_plain_member(value) for value in members.values()),
             "vendor install %s members in %s must be relative paths of plain names" % (kind, registry_path))
    registered = entry.get("version")
    return {"kind": kind, "path": Path(path), "version_pinned": pinned["version"], "version_registered": registered,
            "version_match": registered == pinned["version"],
            "members": {name: Path(path) / value for name, value in members.items()},
            "verify": entry.get("verify"), "registry": str(registry_path), "pin_path": str(pin_path),
            "reference_tools_root": str(root), "root_source": source}


def vendor_member(selection, name):
    """A named member of a vendor install selection; an absent member fails closed naming the registry."""
    path = selection["members"].get(name)
    _require(path is not None and path.exists(),
             "vendor install %s member %s is %s in %s. Next step: correct the entry or the install."
             % (selection["kind"], name, "unregistered" if path is None else "absent at %s" % path,
                selection["registry"]))
    return path


def python_interpreter(pin_path=None):
    """The expected Python minor version beside the running interpreter: recorded, never refused."""
    pin_path, record = _pin(pin_path)
    expected = record.get("python", {}).get("version")
    observed = platform.python_version()
    return {"kind": "python", "version_pinned": expected, "version_observed": observed,
            "version_match": expected is not None and ".".join(observed.split(".")[:2]) == expected,
            "executable": sys.executable, "pin_path": str(pin_path)}


def resolve(kind, repo_root, environ=None, pin_path=None):
    """The resolution record of any kind (`native_c`, `host_c`, a vendor kind or `python`)."""
    if kind == "host_c":
        return host_c_toolchain(repo_root, environ, pin_path)
    if kind in BUNDLE_KEYS:
        return bundle_toolchain(kind, repo_root, environ, pin_path)
    if kind in VENDOR_KINDS:
        return vendor_install(kind, repo_root, environ, pin_path)
    if kind == "python":
        return python_interpreter(pin_path)
    raise ReferenceToolsError("unknown kind %r (kinds: %s, python)" % (kind, ", ".join((*BUNDLE_KEYS, *VENDOR_KINDS))))


def _json_value(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    return value


def main(argv):
    if len(argv) != 1:
        print("usage: reference_tools.py <%s|python>" % "|".join((*BUNDLE_KEYS, *VENDOR_KINDS)), file=sys.stderr)
        return 2
    repo_root = Path(__file__).resolve().parents[3]
    try:
        record = resolve(argv[0], repo_root)
    except ReferenceToolsError as error:
        print("reference_tools: %s" % error, file=sys.stderr)
        return 1
    print(json.dumps(_json_value(record), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
