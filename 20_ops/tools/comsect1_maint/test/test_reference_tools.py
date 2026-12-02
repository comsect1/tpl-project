# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""Bundle and vendor kinds of the reference toolchain rule, and the Python record; fixtures removed through 99_trash."""
import json
import platform
import unittest

import maint_support as support

reference = support.package_module("reference_tools")


class TemplatePinTests(unittest.TestCase):
    def test_template_pin_names_every_kind(self):
        record = reference.load_pin(reference.PIN_FILE)
        self.assertEqual(record["host_c"]["bundle"], "gcc_ucrt64_" + record["host_c"]["version"])
        self.assertEqual(record["cross_c"]["bundle"], "llvm_resource_" + record["cross_c"]["version"])
        self.assertRegex(record["python"]["version"], r"^[0-9]+\.[0-9]+$")
        self.assertEqual(set(record["vendor"]), set(reference.VENDOR_KINDS))

    def test_unknown_pin_member_and_vendor_kind_are_refused(self):
        work = support.Run("reference_pin")
        try:
            base = work.folder("pin")
            pin = reference.load_pin(reference.PIN_FILE)
            for change in ({"extra": {}}, {"vendor": {"unknown": {"version": "1"}}}, {"python": {"version": "3"}}):
                path = base / "pin.json"
                path.write_text(json.dumps(dict(pin, **change)), encoding="utf-8")
                with self.subTest(change=change), self.assertRaises(reference.ReferenceToolsError):
                    reference.load_pin(path)
        finally:
            work.close()


class KindResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = support.Run("reference_kinds")

    @classmethod
    def tearDownClass(cls):
        cls.work.close()

    def setUp(self):
        self.base = self.work.folder(self._testMethodName)
        self.tools = self.base / "layout" / "00_reference" / "tools"
        self.repo = self.base / "layout" / "10_family" / "repository"
        self.repo.mkdir(parents=True)
        self.install = self.base / "vendor" / "ewarm"
        (self.install / "arm" / "bin").mkdir(parents=True)
        (self.install / "arm" / "bin" / "iccarm.exe").write_bytes(b"fixture")
        host = self.tools / "gcc_test" / "ucrt64" / "bin"
        host.mkdir(parents=True)
        (host / "gcc.exe").write_bytes(b"fixture")
        (self.tools / "gcc_test" / "provenance.json").write_text(
            json.dumps({"kind": "host_c_toolchain", "compiler": "ucrt64/bin/gcc.exe", "bin_dir": "ucrt64/bin"}),
            encoding="utf-8")
        self.pin_path = self.base / "reference_toolchain.json"
        self.pin_path.write_text(json.dumps({
            "schema": reference.PIN_SCHEMA,
            "native_c": {"toolchain": "llvm", "version": "0.0.1", "bundle": "llvm_test", "release_tag": "t",
                         "archive_name": "t.tar.xz", "archive_sha256": "a" * 64, "provenance": "provenance.json",
                         "provenance_sha256": "b" * 64},
            "host_c": {"toolchain": "gcc", "version": "0.0.2", "bundle": "gcc_test", "distribution": "test",
                       "package": "gcc-test", "provenance": "provenance.json", "provenance_sha256": "c" * 64},
            "python": {"version": "3.0"},
            "vendor": {"iar_ewarm": {"version": "9.70.4"}, "flutter": {"version": "1.0.0"}}}), encoding="utf-8")
        self.register("9.70.4")

    def register(self, version, path=None):
        (self.tools / reference.REGISTRY_FILE).write_text(json.dumps({
            "schema": reference.REGISTRY_SCHEMA,
            "iar_ewarm": {"path": str(path or self.install), "version": version,
                          "members": {"iccarm": "arm/bin/iccarm.exe", "icstat": "arm/bin/icstat.exe"}}}),
            encoding="utf-8")

    def vendor(self, kind="iar_ewarm"):
        return reference.vendor_install(kind, self.repo, {}, self.pin_path)

    def test_host_c_resolves_compiler_and_bin_dir_from_the_provenance(self):
        selection = reference.host_c_toolchain(self.repo, {}, self.pin_path)
        self.assertEqual(selection["compiler"], self.tools / "gcc_test" / "ucrt64" / "bin" / "gcc.exe")
        self.assertEqual(selection["bin_dir"], self.tools / "gcc_test" / "ucrt64" / "bin")
        self.assertTrue(selection["root_source"].startswith("layout ancestor"))

    def test_vendor_entry_resolves_members_and_records_a_version_difference(self):
        selection = self.vendor()
        self.assertTrue(selection["version_match"])
        self.assertEqual(reference.vendor_member(selection, "iccarm"), self.install / "arm" / "bin" / "iccarm.exe")
        with self.assertRaises(reference.ReferenceToolsError) as caught:
            reference.vendor_member(selection, "icstat")
        self.assertIn("absent", str(caught.exception))
        self.register("9.70.1")
        selection = self.vendor()
        self.assertFalse(selection["version_match"])
        self.assertEqual((selection["version_pinned"], selection["version_registered"]), ("9.70.4", "9.70.1"))

    def test_missing_registry_entry_or_path_fails_closed_with_a_next_step(self):
        with self.assertRaises(reference.ReferenceToolsError) as caught:
            self.vendor("flutter")
        self.assertIn("Next step", str(caught.exception))
        with self.assertRaises(reference.ReferenceToolsError):
            self.vendor("vectorcast")
        self.register("9.70.4", path=self.base / "absent")
        with self.assertRaises(reference.ReferenceToolsError) as caught:
            self.vendor()
        self.assertIn("not an absolute existing directory", str(caught.exception))
        (self.tools / reference.REGISTRY_FILE).unlink()
        with self.assertRaises(reference.ReferenceToolsError) as caught:
            self.vendor()
        self.assertIn("no vendor install registry", str(caught.exception))

    def test_python_records_the_expected_minor_beside_the_running_one(self):
        record = reference.python_interpreter(self.pin_path)
        self.assertEqual(record["version_pinned"], "3.0")
        self.assertEqual(record["version_observed"], platform.python_version())
        self.assertFalse(record["version_match"])


if __name__ == "__main__":
    unittest.main()
