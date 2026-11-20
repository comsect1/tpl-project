# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""process: link refusal, checked paths, the exact-run quarantine and the process timeout."""
import os
import pathlib
import sys
import types
import unittest
from unittest import mock

import maint_support as support

process = support.process


class ProcessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = support.Run("process")

    @classmethod
    def tearDownClass(cls):
        cls.work.close()

    def test_absent_path_is_no_link_and_repo_paths_check(self):
        self.assertFalse(process.is_link(str(self.work.path / "absent")))
        self.assertEqual(process.checked_path(str(self.work.path)), os.path.abspath(str(self.work.path)))

    def directory_link(self, link, target):
        """`link` as a directory symbolic link or, failing that, a junction to `target`; skips if neither."""
        for create in (lambda: os.symlink(str(target), str(link), target_is_directory=True),
                       lambda: __import__("_winapi").CreateJunction(str(target), str(link))):
            try:
                create()
            except (OSError, NotImplementedError, ImportError, AttributeError):
                continue
            self.addCleanup(lambda: os.path.lexists(str(link)) and (os.rmdir if os.name == "nt" else os.unlink)(str(link)))
            return
        self.skipTest("neither a directory symbolic link nor a junction can be created here")

    def test_checked_path_admits_only_locations_below_the_root(self):
        base = self.work.folder("containment")
        root = base / "repo"
        root.mkdir()
        inside = root / "absent" / "deeper"
        self.assertEqual(process.checked_path(str(inside), str(root)), os.path.abspath(str(inside)))
        self.assertEqual(process.checked_path(str(root), str(root)), os.path.abspath(str(root)))
        refused = {
            "a sibling folder": base / "elsewhere" / "x",
            "a name that only starts like the root": base / "repo_twin" / "x",
            "a dot-dot escape": root / "absent" / ".." / ".." / "elsewhere",
            "the parent of the root": base,
        }
        for label, candidate in refused.items():
            with self.subTest(label):
                with self.assertRaisesRegex(RuntimeError, "outside the repository"):
                    process.checked_path(str(candidate), str(root))

    @unittest.skipUnless(os.name == "nt", "a second drive letter exists on Windows only")
    def test_checked_path_refuses_another_drive(self):
        drive = os.path.splitdrive(os.path.abspath(str(self.work.path)))[0].upper()
        other = "Q:" if drive != "Q:" else "R:"
        with self.assertRaisesRegex(RuntimeError, "outside the repository"):
            process.checked_path(other + "\\scratch\\run", str(self.work.path))

    def test_checked_path_refuses_a_real_link_below_and_at_the_root(self):
        base = self.work.folder("linked_components")
        root = base / "repo"
        (root / "real").mkdir(parents=True)
        self.directory_link(root / "hop", root / "real")
        with self.assertRaisesRegex(RuntimeError, "linked or reparse-point path: .*hop"):
            process.checked_path(str(root / "hop" / "run"), str(root))
        self.directory_link(base / "alias", root)
        with self.assertRaisesRegex(RuntimeError, "linked or reparse-point path: .*alias"):
            process.checked_path(str(base / "alias" / "real"), str(base / "alias"))

    def test_check_tree_lists_files_with_digests_and_refuses_a_link_entry(self):
        tree = self.work.folder("inventory")
        support.write(tree / "top.txt", "a")
        support.write(tree / "sub" / "leaf.txt", "a")
        self.assertEqual(process.check_tree(str(tree)), [
            ("sub", "directory", None),
            (os.path.join("sub", "leaf.txt"), "file", process.sha256_text("a")),
            ("top.txt", "file", process.sha256_text("a")),
        ])
        outside = self.work.folder("inventory_target")
        self.directory_link(tree / "sub" / "door", outside)
        with self.assertRaisesRegex(RuntimeError, "linked or reparse-point child: .*door"):
            process.check_tree(str(tree))

    def test_quarantine_takes_the_expected_run_and_nothing_else(self):
        expected = self.work.folder("quarantine_expected")
        support.write(expected / "a" / "b.txt", "content\n")
        decoy = self.work.folder("quarantine_decoy")
        support.write(decoy / "kept.txt", "decoy\n")
        child = "process_test_" + self.work.run_id
        moved = []
        real_rename = os.rename
        with mock.patch.object(process.os, "rename", side_effect=lambda a, b: (moved.append(a), real_rename(a, b))):
            with self.assertRaisesRegex(RuntimeError, "not the exact run directory"):
                process.quarantine(str(decoy), str(expected), child, str(support.REPO_ROOT))
            self.assertEqual((moved, (decoy / "kept.txt").read_text(encoding="utf-8")), ([], "decoy\n"))
            lines = []
            process.quarantine(str(expected), str(expected), child, str(support.REPO_ROOT),
                               announce=lines.append, prune_levels=0)
        self.assertEqual(moved, [os.path.abspath(str(expected))])
        self.assertFalse(expected.exists())
        self.assertTrue(decoy.is_dir())
        self.assertFalse((support.REPO_ROOT / "99_trash" / child).exists())
        self.assertEqual(len(lines), 1)
        self.assertIn("entries=2", lines[0])

    @unittest.skipUnless(os.name == "nt", "case-folded paths exist on Windows only")
    def test_checked_path_compares_segments_case_folded(self):
        """C2: on a case-folding platform the spelling of the root does not decide containment."""
        root = self.work.folder("case_folded")
        inside = root / "Run"
        self.assertEqual(process.checked_path(str(inside).lower(), str(root).upper()),
                         os.path.abspath(str(inside).lower()))

    def test_check_tree_refuses_a_file_replaced_while_it_is_read(self):
        """I3: a digest counts only for the file that was listed; another identity is refused."""
        tree = self.work.folder("replaced_entry")
        leaf = support.write(tree / "leaf.txt", "a")
        real_fstat = os.fstat

        def fstat(descriptor):
            info = real_fstat(descriptor)
            return types.SimpleNamespace(st_dev=info.st_dev, st_ino=info.st_ino + 1, st_size=info.st_size,
                                         st_mtime_ns=info.st_mtime_ns, st_mode=info.st_mode)

        with mock.patch.object(process.os, "fstat", side_effect=fstat):
            with self.assertRaisesRegex(RuntimeError, "changed while it was read: .*leaf"):
                process.check_tree(str(tree))
        self.assertEqual(leaf.read_text(encoding="utf-8"), "a")

    def test_quarantine_child_must_be_one_plain_segment(self):
        """Q2: a child name that leaves 99_trash or names a deeper folder is refused before any move."""
        run = self.work.folder("quarantine_segment")
        support.write(run / "f.txt", "kept\n")
        for name in (os.path.join("nested", "child"), os.path.join("..", "escape"), "."):
            with self.subTest(name=name), mock.patch.object(process.os, "rename") as rename:
                with self.assertRaisesRegex(RuntimeError, "one plain segment"):
                    process.quarantine(str(run), str(run), name, str(support.REPO_ROOT))
                rename.assert_not_called()
        self.assertEqual((run / "f.txt").read_text(encoding="utf-8"), "kept\n")

    def test_quarantine_keeps_a_child_whose_content_changed_in_the_move(self):
        """Q5: the child is deleted only when its inventory equals the run's; otherwise it stays."""
        base = self.work.folder("quarantine_changed")
        root = base / "repo"
        run = root / "90_temps" / "scratch" / "tool" / "run-1"
        support.write(run / "f.txt", "before\n")
        child = root / "99_trash" / "changed_child"
        real_rename = os.rename

        def rename_and_alter(source, target):
            real_rename(source, target)
            support.write(pathlib.Path(target) / "f.txt", "after\n")

        with mock.patch.object(process.os, "rename", side_effect=rename_and_alter), \
                mock.patch.object(process.shutil, "rmtree") as rmtree:
            with self.assertRaisesRegex(RuntimeError, "differs from the run"):
                process.quarantine(str(run), str(run), "changed_child", str(root))
        rmtree.assert_not_called()
        self.assertEqual((child / "f.txt").read_text(encoding="utf-8"), "after\n")

    def test_pruning_never_removes_the_root(self):
        """Q6: empty parents go, the root itself stays even when it is left empty."""
        root = self.work.folder("prune_root") / "repo"
        run = root / "run-1"
        support.write(run / "f.txt", "x\n")
        process.quarantine(str(run), str(run), "prune_child", str(root), prune_levels=2)
        self.assertFalse(run.exists())
        self.assertTrue(root.is_dir())
        self.assertEqual(os.listdir(str(root)), ["99_trash"])

    def test_run_process_kills_the_tree_on_timeout(self):
        script = support.FIXTURES / "process" / "sleep_child.py"
        log = self.work.path / "timeout.txt"
        with self.assertRaises(process.ProcessError) as caught:
            process.run_process("sleeper", [sys.executable, "-I", "-B", script], 2, self.work.path, log)
        self.assertEqual(caught.exception.kind, "timeout")
        self.assertIn("process tree killed", log.read_text(encoding="utf-8"))

    def test_run_process_start_failure_and_output(self):
        with self.assertRaises(process.ProcessError) as caught:
            process.run_process("absent", [str(self.work.path / "absent.exe")], 5, self.work.path)
        self.assertEqual(caught.exception.kind, "start")
        code, out, _ = process.run_process("echo", [sys.executable, "-I", "-B", "-c", "import sys; sys.stdout.buffer.write(chr(233).encode('utf-8'))"], 30, self.work.path)
        self.assertEqual((code, out.strip()), (0, "é"))

    def test_run_id_and_digests(self):
        self.assertIsNotNone(process.RUN_ID_PATTERN.fullmatch(process.new_run_id("x")))
        self.assertEqual(process.sha256_text("a"), "ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb")


if __name__ == "__main__":
    unittest.main()
