# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""gate: the derived lane configuration and the exact scratch cleanup (the hardened guards)."""
import contextlib
import io
import json
import os
import pathlib
import shutil
import types
import unittest
from unittest import mock

import maint_support as support

gate = support.package_module("gate")
native_gate = support.package_module("native_gate")
registry = support.package_module("registry")
process = support.process


class GateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = support.Run("gate")

    @classmethod
    def tearDownClass(cls):
        cls.work.close()

    def test_derived_config_carries_the_registry_and_passive_roots(self):
        root = self.work.folder("derived")
        support.c_cell(root, "horizon", "wsb")
        support.c_cell(root, "engine", "wsb")
        support.write(root / "10_pkg" / "binding" / "include" / "x.h", "/* passive */\n")
        cells = {"horizon": support.c_entry("horizon"),
                 "engine": support.c_entry("engine", depends_on=["horizon"], definitions={"X": "1"},
                                           passive_include_roots=["10_pkg/binding/include"],
                                           hosted_include_roots=["C:/sdk/include"])}
        settings = support.product(root, "wsb", cells, cores={})
        support.write(root / "20_ops" / "tools" / "product_hooks.py",
                      "def gate_publications(cell, config):\n"
                      "    return [{'canonical_root': 'C:/sdk', 'inventory_member': 'sdk.swidtag',\n"
                      "             'declaration_member': 'binding/native_publication.json'}]\n")
        cell = registry.load_registry(settings)["cells"]["engine"]
        with mock.patch.object(gate, "BASE_CONFIG", str(support.FIXTURES / "native_gate_config.json")), \
                mock.patch.object(gate, "REPO_ROOT", str(root)):
            config = gate.derived_config(cell, "windows")
        build = config["build"]
        self.assertEqual(build["external_include_roots"], ["10_pkg/c/horizon/membrane", "10_pkg/binding/include"])
        self.assertEqual(build["system_include_roots"], ["C:/sdk/include"])
        self.assertEqual(build["definitions"], {"X": "1"})
        self.assertEqual(config["publications"][0]["inventory_member"], "sdk.swidtag")

    def test_the_abolished_composition_context_member_declares_no_standard(self):
        root = self.work.folder("abolished")
        support.c_cell(root, "engine", "dcb", manifest={
            "kind": "code", "composition_context": {"hosted_vocabularies": [{"id": "fnd-sdk-standard"}]}})
        support.c_cell(root, "plain", "dcb", manifest={"kind": "code", "hosted_vocabularies": [{"id": "other"}]})
        settings = support.product(root, "dcb", {"engine": support.c_entry("engine"), "plain": support.c_entry("plain")})
        cells = registry.load_registry(settings)["cells"]
        self.assertFalse(cells["engine"].adopts_standard)
        self.assertFalse(cells["plain"].adopts_standard)

    def test_declared_in_repository_foundation_is_a_system_root_the_lane_admits(self):
        root = self.work.folder("declared")
        # Decision D31: `hosted_vocabularies` is a top-level member of a code Cell's comsect1.json.
        support.c_cell(root, "engine", "dcb", manifest={
            "kind": "code", "product": "dcb", "languages": ["c"],
            "hosted_vocabularies": [{"id": "fnd-sdk-standard", "family": "library", "language": "c",
                                     "headers": ["comsect1_provider.h"]}]})
        settings = support.product(root, "dcb", {"engine": support.c_entry("engine")})
        declared = "10_pkg/deps/fnd-platform-architecture"
        support.write(root / declared / "10_pkg" / "include" / "comsect1_provider.h", "/* standard */\n")
        support.write(root / ".gitmodules", '[submodule "fnd"]\n\tpath = %s\n' % declared)
        support.write(root / "10_pkg" / "components" / "fnd_sdk_standard.json", json.dumps(
            {"commit": "f" * 40, "root_variable": "DCB_FND_SDK_STANDARD_ROOT", "deps_path": declared,
             "public_header": "10_pkg/include/comsect1_provider.h"}) + "\n")
        cell = registry.load_registry(settings)["cells"]["engine"]
        include = os.path.join(os.path.realpath(str(root)), *declared.split("/"), "10_pkg", "include")
        with mock.patch.dict(os.environ, {"DCB_FND_SDK_STANDARD_ROOT": ""}), \
                mock.patch.object(gate, "BASE_CONFIG", str(support.FIXTURES / "native_gate_config.json")), \
                mock.patch.object(gate, "REPO_ROOT", str(root)):
            config = gate.derived_config(cell, "windows")
        self.assertTrue(cell.adopts_standard)
        self.assertEqual(config["build"]["system_include_roots"], [include.replace("\\", "/")])
        with mock.patch.object(native_gate, "REPO_ROOT", pathlib.Path(str(root))):
            self.assertEqual(native_gate.system_directories(config),
                             [pathlib.Path(include).resolve()])
            config["build"]["system_include_roots"] = [str(root / "10_pkg" / "c" / "engine").replace("\\", "/")]
            with self.assertRaisesRegex(native_gate.ToolError, "inside this repository outside 10_pkg/deps/"):
                native_gate.system_directories(config)
            config["build"]["system_include_roots"] = [str(root / "10_pkg" / "deps").replace("\\", "/")]
            with self.assertRaisesRegex(native_gate.ToolError, "inside this repository outside 10_pkg/deps/"):
                native_gate.system_directories(config)

    def test_derived_config_without_hooks_keeps_the_base_members(self):
        root = self.work.folder("plain")
        support.c_cell(root, "engine", "dcb")
        settings = support.product(root, "dcb", {"engine": support.c_entry("engine")})
        cell = registry.load_registry(settings)["cells"]["engine"]
        with mock.patch.object(gate, "BASE_CONFIG", str(support.FIXTURES / "native_gate_config.json")):
            config = gate.derived_config(cell, "windows")
        base = json.loads((support.FIXTURES / "native_gate_config.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(config), sorted(base))


RUN_ID = "gate-engine-windows-0001"


def make_link(kind, link, target):
    """Create a `kind` link ("symlink" or "junction") at `link` pointing to the directory `target`."""
    if kind == "symlink":
        os.symlink(str(target), str(link), target_is_directory=True)
    else:
        import _winapi
        _winapi.CreateJunction(str(target), str(link))


def drop_link(link):
    if os.path.lexists(str(link)):
        (os.rmdir if os.name == "nt" else os.unlink)(str(link))


def snapshot(folder):
    """{relative posix path: text} of every file below `folder`."""
    folder = pathlib.Path(folder)
    return {item.relative_to(folder).as_posix(): item.read_text(encoding="utf-8")
            for item in sorted(folder.rglob("*")) if item.is_file()}


class GateScratchCleanupTest(unittest.TestCase):
    """gate.quarantine: the one scratch run of a Gate invocation goes through 99_trash, nothing else does.

    Each case builds its own miniature repository (90_temps/scratch/gate/<run>, 99_trash) inside the
    test module's run folder and points gate.REPO_ROOT at it, so the real move, inventory and pruning run."""

    @classmethod
    def setUpClass(cls):
        cls.work = support.Run("gate_cleanup")

    @classmethod
    def tearDownClass(cls):
        cls.work.close()

    def repository(self):
        root = self.work.folder(self.id().rsplit(".", 1)[-1])
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(gate, "REPO_ROOT", str(root)).start()
        return root

    @staticmethod
    def scratch_of(root, run_id=RUN_ID):
        return root / "90_temps" / "scratch" / "gate" / run_id

    def seeded_run(self, root, run_id=RUN_ID):
        run = self.scratch_of(root, run_id)
        support.write(run / "config.json", '{"build": {}}\n')
        support.write(run / "nested" / "deep" / "note.txt", run_id + "\n")
        return run

    def trash_child(self, root, run_id=RUN_ID):
        return root / "99_trash" / ("gate_cleanup_" + run_id)

    def clean(self, run, run_id=RUN_ID):
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            gate.quarantine(str(run), run_id)
        return captured.getvalue()

    def assert_refused(self, run, run_id, pattern, kept):
        """The cleanup of `run` as `run_id` raises `pattern`; `kept` (a seeded run) is byte-identical after."""
        before = snapshot(kept)
        with mock.patch.object(process.os, "rename", wraps=os.rename) as rename, \
                mock.patch.object(process.shutil, "rmtree", wraps=shutil.rmtree) as rmtree:
            with self.assertRaisesRegex(RuntimeError, pattern):
                self.clean(run, run_id)
        rename.assert_not_called()
        rmtree.assert_not_called()
        self.assertEqual(snapshot(kept), before)

    # ---------------------------------------------------------------- accepted run

    def test_named_run_leaves_no_trace_and_its_empty_parents_go(self):
        root = self.repository()
        run = self.seeded_run(root)
        output = self.clean(run)
        self.assertFalse(run.exists())
        self.assertFalse(self.trash_child(root).exists())
        self.assertFalse((root / "90_temps" / "scratch" / "gate").exists())
        self.assertFalse((root / "90_temps" / "scratch").exists())
        self.assertTrue((root / "90_temps").is_dir(), "pruning stops two levels above the run")
        self.assertTrue((root / "99_trash").is_dir())
        self.assertEqual(os.listdir(str(root / "99_trash")), [])
        lines = output.splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("gate cleanup: preview source="))
        self.assertIn("entries=4", lines[0])
        self.assertIn(str(self.trash_child(root)), lines[0])

    def test_sibling_runs_and_their_shared_folder_survive(self):
        root = self.repository()
        run = self.seeded_run(root)
        sibling = self.seeded_run(root, "gate-engine-arm-0002")
        neighbour = support.write(root / "90_temps" / "scratch" / "build" / "keep.txt", "build run\n")
        expected = snapshot(sibling)
        self.clean(run)
        self.assertFalse(run.exists())
        self.assertEqual(snapshot(sibling), expected)
        self.assertEqual(sorted(os.listdir(str(run.parent))), ["gate-engine-arm-0002"])
        self.assertEqual(neighbour.read_text(encoding="utf-8"), "build run\n")

    # ---------------------------------------------------------------- refused locations

    def test_every_location_but_the_named_run_is_refused(self):
        root = self.repository()
        run = self.seeded_run(root)
        self.seeded_run(root, "x")
        other_class = root / "90_temps" / "scratch" / "build" / RUN_ID
        support.write(other_class / "f.txt", "x\n")
        outside = self.work.path / "outside_repository" / "90_temps" / "scratch" / "gate" / RUN_ID
        support.write(outside / "f.txt", "x\n")
        cases = (
            ("another run id", self.scratch_of(root, "x"), "exact run directory"),
            ("the gate folder itself", run.parent, "exact run directory"),
            ("a folder inside the run", run / "nested", "exact run directory"),
            ("the same id under another tool", other_class, "exact run directory"),
            ("the same layout outside the repository", outside, "outside the repository"),
        )
        for label, candidate, pattern in cases:
            with self.subTest(label):
                self.assert_refused(candidate, RUN_ID, pattern, run)
                self.assertTrue(candidate.exists())
                self.assertFalse(self.trash_child(root).exists())

    def test_absent_run_is_refused(self):
        root = self.repository()
        (root / "90_temps" / "scratch" / "gate").mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError, "missing run"):
            self.clean(self.scratch_of(root))
        self.assertTrue((root / "90_temps" / "scratch" / "gate").is_dir())

    def test_occupied_quarantine_child_is_refused_and_kept(self):
        root = self.repository()
        run = self.seeded_run(root)
        occupant = support.write(self.trash_child(root) / "earlier.txt", "not ours\n")
        self.assert_refused(run, RUN_ID, "existing quarantine child", run)
        self.assertEqual(occupant.read_text(encoding="utf-8"), "not ours\n")

    # ---------------------------------------------------------------- link kinds

    def linked_ancestor_refused(self, kind):
        """`90_temps/scratch` is a `kind` link to a folder outside the repository that holds the run."""
        root = self.repository()
        elsewhere = self.work.folder(self.id().rsplit(".", 1)[-1] + "_target")
        support.write(elsewhere / "gate" / RUN_ID / "config.json", "{}\n")
        (root / "90_temps").mkdir()
        link = root / "90_temps" / "scratch"
        try:
            make_link(kind, link, elsewhere)
        except (OSError, NotImplementedError, ImportError, AttributeError) as error:
            self.skipTest("cannot create a %s here: %s" % (kind, error))
        self.addCleanup(drop_link, link)
        self.assert_refused(self.scratch_of(root), RUN_ID, "linked or reparse-point path", elsewhere)
        self.assertTrue((elsewhere / "gate" / RUN_ID / "config.json").is_file())
        self.assertFalse((root / "99_trash").exists())

    def test_symbolic_link_ancestor_is_refused(self):
        self.linked_ancestor_refused("symlink")

    @unittest.skipUnless(os.name == "nt", "directory junctions exist on Windows only")
    def test_junction_ancestor_is_refused(self):
        self.linked_ancestor_refused("junction")

    def test_reparse_attribute_alone_marks_a_link(self):
        """A reparse point that is neither a symbolic link nor a junction (st_file_attributes 0x400)."""
        root = self.repository()
        run = self.seeded_run(root)
        flagged = os.path.normcase(str(root / "90_temps"))
        real_lstat = os.lstat

        def lstat(path, *args, **kwargs):
            info = real_lstat(path, *args, **kwargs)
            if os.path.normcase(os.fspath(path)) != flagged:
                return info
            return types.SimpleNamespace(st_mode=info.st_mode, st_file_attributes=process.REPARSE_FLAG)

        with mock.patch.object(process.os, "lstat", side_effect=lstat):
            self.assertTrue(process.is_link(flagged))
            self.assertFalse(process.is_link(str(run)))
        with mock.patch.object(process.os, "lstat", side_effect=lstat):
            self.assert_refused(run, RUN_ID, "linked or reparse-point path", run)

    def test_linked_trash_root_is_refused(self):
        root = self.repository()
        run = self.seeded_run(root)
        (root / "99_trash").mkdir()
        trash = os.path.normcase(str(root / "99_trash"))
        real = process.is_link
        with mock.patch.object(process, "is_link", side_effect=lambda path: os.path.normcase(path) == trash or real(path)):
            self.assert_refused(run, RUN_ID, "linked or reparse-point path", run)

    def test_link_inside_the_run_stops_the_inventory(self):
        root = self.repository()
        run = self.seeded_run(root)
        target = self.work.folder(self.id().rsplit(".", 1)[-1] + "_target")
        support.write(target / "foreign.txt", "outside\n")
        link = run / "nested" / "escape"
        for kind in ("symlink", "junction"):
            try:
                make_link(kind, link, target)
                break
            except (OSError, NotImplementedError, ImportError, AttributeError):
                continue
        else:
            self.skipTest("this platform creates neither a symbolic link nor a junction")
        self.addCleanup(drop_link, link)
        with mock.patch.object(process.os, "rename") as rename:
            with self.assertRaisesRegex(RuntimeError, "linked or reparse-point child"):
                self.clean(run)
        rename.assert_not_called()
        self.assertTrue((run / "config.json").is_file())
        self.assertEqual((target / "foreign.txt").read_text(encoding="utf-8"), "outside\n")


if __name__ == "__main__":
    unittest.main()
