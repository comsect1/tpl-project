# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""Helpers every maintainer tool shares (Python standard library only).

Repository discovery, run ids, child processes without a window and with a
timeout that kills the whole process tree, link and reparse refusal, the
exact-run quarantine through `99_trash`, digests and LF UTF-8 writes.
"""

import datetime
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys

PACKAGE_ROOT = os.path.dirname(os.path.abspath(__file__))
TOOLS_ROOT = os.path.dirname(PACKAGE_ROOT)
REPO_ROOT = os.path.abspath(os.path.join(TOOLS_ROOT, "..", ".."))
# The one in-repository home of declared dependency checkouts (Git submodules), repository-relative
# segments: a consumed checkout inside the repository lies below it, never elsewhere.
DEPS_FOLDER = ("10_pkg", "deps")

RUN_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
REPARSE_FLAG = stat.FILE_ATTRIBUTE_REPARSE_POINT
READ_BLOCK_BYTES = 1 << 20
TRASH_FOLDER = "99_trash"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200


class ProcessError(Exception):
    """A child process could not start (`kind` "start") or exceeded its timeout (`kind` "timeout")."""

    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind
        self.message = message


def new_run_id(prefix="run", precise=True):
    """`<prefix>-<UTC stamp>-<pid>`; `precise` adds microseconds to the stamp."""
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ" if precise else "%Y%m%dT%H%M%SZ")
    return "%s-%s-%d" % (prefix, stamp, os.getpid())


def window_flags():
    """`creationflags` of a child that never opens a window (0 off Windows)."""
    return CREATE_NO_WINDOW if os.name == "nt" else 0


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(READ_BLOCK_BYTES), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_text(path, text):
    """Write `text` as UTF-8 with LF line ends."""
    pathlib.Path(path).write_text(text, encoding="utf-8", newline="\n")


def write_json(path, value, sort_keys=False):
    write_text(path, json.dumps(value, indent=2, sort_keys=sort_keys) + "\n")


def load_sibling(directory, file_name, module_name):
    """Load `<directory>/<file_name>` as module `module_name` (registered in sys.modules)."""
    spec = importlib.util.spec_from_file_location(module_name, os.path.join(directory, file_name))
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- processes

def kill_tree(process):
    """Kill a child and every process it started."""
    if os.name == "nt":
        taskkill = os.path.join(os.environ.get("SystemRoot", "C:/Windows"), "System32", "taskkill.exe")
        try:
            subprocess.run([taskkill, "/F", "/T", "/PID", str(process.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
                           creationflags=CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            pass
    else:
        import signal
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        process.kill()
    except OSError:
        pass


def run_process(name, command, timeout, cwd, log_path=None, env=None):
    """Run one process without a window, stdin closed; return (exit code, stdout text, stderr text).

    Text is decoded as UTF-8. On timeout the whole tree is killed and ProcessError("timeout") raised;
    a process that cannot start raises ProcessError("start"). `log_path` receives the exit and output."""
    options = {}
    if os.name == "nt":
        options["creationflags"] = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    try:
        process = subprocess.Popen([str(part) for part in command], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=str(cwd), env=env, **options)
    except OSError as error:
        raise ProcessError("start", "%s could not start: %s" % (name, error))
    try:
        out_bytes, err_bytes = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_tree(process)
        try:
            process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        if log_path is not None:
            write_text(log_path, "timeout after %d s; process tree killed\n" % timeout)
        raise ProcessError("timeout", "%s exceeded %d s; process tree killed" % (name, timeout))
    out = out_bytes.decode("utf-8", errors="replace")
    err = err_bytes.decode("utf-8", errors="replace")
    if log_path is not None:
        write_text(log_path, "exit=%d\n--- stdout\n%s\n--- stderr\n%s\n" % (process.returncode, out, err))
    return process.returncode, out, err


def default_jobs():
    """The worker count of a parallel build step: the logical processors of the host."""
    return max(1, os.cpu_count() or 1)


def ordered_map(function, items, jobs):
    """`[function(item) for item in items]` on at most `jobs` worker threads (for child processes).

    Results keep the order of `items` whatever the completion order. After the first failure no further
    item starts; the running ones finish, and the failure of the earliest failed item is raised."""
    items = list(items)
    if jobs is None:
        jobs = default_jobs()
    if jobs < 1:
        raise ValueError("jobs must be at least 1")
    if jobs == 1 or len(items) <= 1:
        return [function(item) for item in items]
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(jobs, len(items))) as pool:
        futures = [pool.submit(function, item) for item in items]
        failure = None
        results = []
        for future in futures:
            if failure is not None:
                future.cancel()
            try:
                results.append(future.result())
            except concurrent.futures.CancelledError:
                results.append(None)
            except BaseException as error:  # noqa: B902 - re-raised after the pool drains
                if failure is None:
                    failure = error
                    for pending in futures:
                        pending.cancel()
                results.append(None)
    if failure is not None:
        raise failure
    return results


# ---------------------------------------------------------------- links and quarantine
#
# The rules L1-L3, C1-C3, I1-I3 and Q1-Q6 of the shared-maintainer-tools design directive
# (section 3.2) are the specification of the functions below.

def is_link(path):
    """L1-L3: whether the entry `path` itself is a symbolic link, a reparse point or a junction."""
    try:
        entry = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    if stat.S_ISLNK(entry.st_mode):
        return True
    if getattr(entry, "st_file_attributes", 0) & REPARSE_FLAG:
        return True
    junction_test = getattr(os.path, "isjunction", None)
    return junction_test is not None and bool(junction_test(path))


def _split_absolute(absolute):
    """(drive, [segment, ...]) of an absolute path; empty segments dropped."""
    drive, tail = os.path.splitdrive(absolute)
    return drive, [segment for segment in tail.split(os.sep) if segment]


def _anchor_to_leaf(absolute):
    """The anchor of `absolute`, then every longer prefix of it, ending with `absolute`."""
    drive, segments = _split_absolute(absolute)
    anchor = drive + os.sep
    return [anchor] + [os.path.join(anchor, *segments[:count]) for count in range(1, len(segments) + 1)]


def checked_path(path, root=REPO_ROOT):
    """C1-C3: the absolute `path`, refused unless it is `root` or below it with no linked component."""
    base, target = os.path.abspath(root), os.path.abspath(path)
    base_drive, base_segments = _split_absolute(os.path.normcase(base))
    target_drive, target_segments = _split_absolute(os.path.normcase(target))
    depth = len(base_segments)
    if target_drive != base_drive or target_segments[:depth] != base_segments:
        raise RuntimeError("outside the repository: %s is not %s or a path below it" % (target, base))
    for component in _anchor_to_leaf(target):
        if is_link(component):
            raise RuntimeError("linked or reparse-point path: %s (never followed)" % component)
    return target


def _identity(info):
    return info.st_dev, info.st_ino


def _unchanged_digest(entry, listed):
    """I3: the sha256 of the regular file `entry` whose listing was `listed`, or a refusal."""
    with open(entry, "rb") as handle:
        descriptor = handle.fileno()
        at_open = os.fstat(descriptor)
        digest = hashlib.sha256()
        while chunk := handle.read(READ_BLOCK_BYTES):
            digest.update(chunk)
        afterwards = os.lstat(entry)
        at_end = os.fstat(descriptor)
    same_file = _identity(listed) == _identity(at_open) == _identity(at_end) == _identity(afterwards)
    steady = (at_open.st_size, at_open.st_mtime_ns) == (at_end.st_size, at_end.st_mtime_ns)
    if not (same_file and steady) or is_link(entry):
        raise RuntimeError("inventory refused, the file changed while it was read: %s" % entry)
    return digest.hexdigest()


def _listed_entry(entry):
    """I2: the lstat of `entry`, refused when the entry itself is linked."""
    if is_link(entry):
        raise RuntimeError("inventory refused, linked or reparse-point child: %s" % entry)
    return os.lstat(entry)


def check_tree(path):
    """I1-I3: [(relative path, "directory" | "file", sha256 or None)] of everything below `path`, sorted."""
    listing = []
    folders = [""]
    while folders:
        folder = folders.pop()
        for name in os.listdir(os.path.join(path, folder)):
            relative = os.path.join(folder, name) if folder else name
            entry = os.path.join(path, relative)
            listed = _listed_entry(entry)
            if stat.S_ISDIR(listed.st_mode):
                listing.append((relative, "directory", None))
                folders.append(relative)
            elif stat.S_ISREG(listed.st_mode):
                listing.append((relative, "file", _unchanged_digest(entry, listed)))
            else:
                raise RuntimeError("inventory refused, neither a directory nor a regular file: %s" % entry)
    listing.sort()
    return listing


def _confirm_moved(run, child, root, identity, inventory):
    """Q5 before the deletion: the run is gone and the child is the run, unchanged."""
    if os.path.lexists(run):
        raise RuntimeError("quarantine refused to delete: %s still exists after the move" % run)
    checked_path(child, root)
    if not os.path.isdir(child):
        raise RuntimeError("quarantine refused to delete: %s is not a directory after the move" % child)
    if _identity(os.stat(child)) != identity:
        raise RuntimeError("quarantine refused to delete: %s is not the directory that was moved" % child)
    if check_tree(child) != inventory:
        raise RuntimeError("quarantine refused to delete: the content of %s differs from the run" % child)


def _prune_empty_parents(run, root, levels):
    """Q6: remove up to `levels` empty parents of `run` strictly below `root`; stop at the first other one."""
    base = os.path.normcase(os.path.abspath(root))
    for parent in [str(folder) for folder in pathlib.PurePath(run).parents][:levels]:
        if os.path.normcase(parent) == base:
            return
        try:
            checked_path(parent, root)
            if os.listdir(parent):
                return
            os.rmdir(parent)
        except (OSError, RuntimeError):
            return


def quarantine(run_dir, expected, child_name, root=REPO_ROOT, announce=None, prune_levels=2):
    """Q1-Q6: move exactly `expected` through `<root>/99_trash/<child_name>`, verify it, delete only that child.

    `announce` receives the one preview line before the move; `prune_levels` bounds the removal of
    the run's empty parents."""
    wanted = os.path.normcase(os.path.abspath(expected))
    run = checked_path(run_dir, root)
    if os.path.normcase(run) != wanted:
        raise RuntimeError("cleanup refused: %s is not the exact run directory %s" % (run, expected))
    trash = checked_path(os.path.join(root, TRASH_FOLDER), root)
    child = checked_path(os.path.join(trash, child_name), root)
    if os.path.dirname(child) != trash or os.path.basename(child) != child_name:
        raise RuntimeError("cleanup refused: quarantine child name %r is not one plain segment" % child_name)
    if not os.path.isdir(run):
        raise RuntimeError("cleanup refused: missing run directory %s" % run)
    if os.path.lexists(child):
        raise RuntimeError("cleanup refused: existing quarantine child %s is left untouched" % child)
    identity = _identity(os.stat(run))
    inventory = check_tree(run)
    os.makedirs(trash, exist_ok=True)
    checked_path(trash, root)
    if announce is not None:
        announce("cleanup: preview source=%s quarantine=%s entries=%d" % (run, child, len(inventory)))
    os.rename(run, child)
    _confirm_moved(run, child, root, identity, inventory)
    shutil.rmtree(child)
    _prune_empty_parents(run, root, prune_levels)
