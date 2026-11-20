# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""Original-path traversal: an input path is walked as written before it is canonicalized.

Rules P1-P4 of the shared-maintainer-tools design directive (section 3.2): a
relative value is anchored at the current directory and a half-rooted Windows
value is refused; from the anchor on, every component reached must exist and
must not be a symbolic link, a reparse point or a junction; `..` steps back
from the component reached so far, and a step onward starts only from a
directory. The answer is the strictly resolved end of the walk. The module
holds no Cell authority. Python standard library only.
"""
import os
import stat
from pathlib import Path

REPARSE_ATTRIBUTE = stat.FILE_ATTRIBUTE_REPARSE_POINT
PARENT_STEP = ".."


def _refuse_linked(component):
    """The lstat of `component` (which must exist), refused when the entry itself is linked."""
    entry = component.lstat()
    linked = stat.S_ISLNK(entry.st_mode) or bool(getattr(entry, "st_file_attributes", 0) & REPARSE_ATTRIBUTE)
    if not linked:
        junction_test = getattr(os.path, "isjunction", None)
        linked = junction_test is not None and bool(junction_test(component))
    if linked:
        raise ValueError("linked or reparse component on the way, never followed: %s" % component)
    return entry


def _anchored(value):
    """P1: `value` as an absolute Path; a drive without a root or a root without a drive is refused."""
    path = Path(value)
    if path.is_absolute():
        return path
    if path.drive or path.root:
        raise ValueError("ambiguous path, rooted without a drive or with a drive but no root: %s" % path)
    return Path.cwd() / path


def checked_path(value):
    """P1-P4: the resolved path of `value` after checking each original component on the way."""
    reached = entry = None
    for step in _anchored(value).parts:  # the first part is the anchor
        if reached is None:
            reached = Path(step)
        elif not stat.S_ISDIR(entry.st_mode):
            raise ValueError("cannot step past a non-directory path component: %s" % reached)
        else:
            reached = reached.parent if step == PARENT_STEP else reached.joinpath(step)
        entry = _refuse_linked(reached)
    return reached.resolve(strict=True)
