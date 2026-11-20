# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Kim Hyeongjeong (comsect1)
"""host_build pure helpers: header functions, the export table, response files and export aliases."""
import json
import os
import unittest
from unittest import mock

import maint_support as support

build = support.package_module("host_build")
registry = support.package_module("registry")

OBJDUMP = """
The Export Tables (interpreted .edata section contents)

[Ordinal/Name Pointer] Table
	[   0] +base[   1] 0000 dcb_engine_open
	[   1] +base[   2] 0001 dcb_engine_close
"""


class HostBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = support.Run("host_build")
        root = cls.work.folder("product")
        support.c_cell(root, "engine", "pbk")
        support.c_cell(root, "provider/analyzer", "pbk")
        support.write(root / "10_pkg" / "c" / "engine" / "membrane" / "xpt_pbk_engine.h",
                      "/* int pbk_engine_hidden(void); */\n// int pbk_engine_line(void);\n"
                      "int pbk_engine_open(void);\nconst char *pbk_engine_name(int index);\n")
        cells = {"engine": support.c_entry("engine"),
                 "analyzer": support.c_entry("provider/analyzer", ("windows", "arm"),
                                             sdk_dependencies=["relay_shell", "relay_wire"],
                                             budget={"cortex-m4": {"text": 2048, "data": 64, "bss": 256}})}
        cls.settings = support.product(root, "provider_package", cells)
        cls.cells = registry.load_registry(cls.settings)["cells"]

    @classmethod
    def tearDownClass(cls):
        cls.work.close()

    def test_header_functions_skip_comments(self):
        self.assertEqual(build.header_functions(self.cells["engine"]), ["pbk_engine_open", "pbk_engine_name"])
        self.assertEqual(build._strip_comments("a /* b */ c // d\ne"), "a  c \ne")

    def test_header_functions_follow_a_declared_function_prefix(self):
        root = self.work.folder("declared_prefix")
        support.c_cell(root, "engine", "wsb")
        support.write(root / "10_pkg" / "c" / "engine" / "membrane" / "xpt_wsb_engine.h",
                      "int horizon_gate_open(void);\nconst char *horizon_sender_name(int index);\n"
                      "int wsb_engine_open(void);\n")
        entry = support.c_entry("engine", function_prefix="horizon_")
        cell = registry.load_registry(support.product(root, "wsb", {"engine": entry}, cores={}))["cells"]["engine"]
        self.assertEqual(build.header_functions(cell), ["horizon_gate_open", "horizon_sender_name"])
        self.assertEqual(build.definition_text(cell, [], build.header_functions(cell), []),
                         "LIBRARY wsb_engine.dll\nEXPORTS\n    horizon_gate_open\n    horizon_sender_name\n")

    def test_export_table(self):
        self.assertEqual(build._export_table(OBJDUMP, "x.dll"), ["dcb_engine_open", "dcb_engine_close"])
        with self.assertRaisesRegex(build.BuildError, "no export table"):
            build._export_table("nothing", "x.dll")

    def test_export_aliases_and_definition_file(self):
        provider = self.cells["analyzer"]
        aliases = build.export_aliases(provider, self.settings)
        self.assertEqual(aliases, [("pbk_provider_describe", "pbk_provider_analyzer_describe"),
                                   ("pbk_provider_attach", "pbk_provider_analyzer_attach"),
                                   ("pbk_provider_release", "pbk_provider_analyzer_release")])
        self.assertEqual(build.export_aliases(self.cells["engine"], self.settings), [])
        text = build.definition_text(provider, [provider], [], aliases)
        self.assertEqual(text, "LIBRARY pbk_provider_analyzer.dll\nEXPORTS\n    pbk_provider_analyzer_registration DATA\n"
                               "    pbk_provider_describe = pbk_provider_analyzer_describe\n"
                               "    pbk_provider_attach = pbk_provider_analyzer_attach\n"
                               "    pbk_provider_release = pbk_provider_analyzer_release\n")
        bad = json.loads(json.dumps(self.settings.raw))
        bad["host_build"]["provider_export_aliases"] = ["other_describe"]
        settings = support.config.Settings(bad, self.settings.repo_root, self.settings.path)
        with self.assertRaisesRegex(build.BuildError, "must start with"):
            build.export_aliases(provider, settings)

    def test_definition_file_without_aliases(self):
        engine = self.cells["engine"]
        self.assertEqual(build.definition_text(engine, [], ["pbk_engine_open"], []),
                         "LIBRARY pbk_engine.dll\nEXPORTS\n    pbk_engine_open\n")

    def test_cl_response_file_and_command(self):
        path = self.work.path / "cl.rsp"
        self.assertEqual(build._response_file(str(path), ["/Ia b", 'x"y']), "@" + str(path))
        self.assertEqual(path.read_text(encoding="utf-8"), '"/Ia b"\n"x\\"y"\n')
        command = build._msvc_unit_command({"cl": "cl.exe"}, self.cells["engine"], ["-I", "a", "-I", "b c"], ["/c"])
        self.assertEqual(command, ["cl.exe", "/nologo", "/std:c17", "/TC", "/W4", "/WX", "/Ia", "/Ib c", "/c"])
        with self.assertRaisesRegex(build.BuildError, "unexpected include"):
            build._msvc_unit_command({"cl": "cl.exe"}, self.cells["engine"], ["-isystem", "a"], [])

    @unittest.skipUnless(os.name == "nt", "Windows command line limit")
    def test_long_gcc_command_goes_through_a_response_file(self):
        gcc = os.path.join(str(self.work.path), "gcc.exe")
        run_dir = self.work.folder("response")
        (run_dir / "tmp").mkdir()
        with mock.patch.object(build, "GCC_PATH", gcc):
            short = [gcc, "--version"]
            self.assertEqual(build._gcc_response_command(short, str(run_dir)), short)
            long = [gcc] + ['-DTEXT_%04d="a \\"b\\" c"' % index for index in range(1200)]
            command = build._gcc_response_command(long, str(run_dir))
            self.assertEqual(command[0], gcc)
            record_path, = (run_dir / "tmp").glob("gcc_*.json")
            record = json.loads(record_path.read_text(encoding="utf-8"))
            self.assertEqual((record["argv"], record["command"]), (long, command))
            with self.assertRaises(FileExistsError):
                build._gcc_response_command(long, str(run_dir))

    def test_sanitizer_selection(self):
        self.assertIsNone(build.parse_sanitize(None))
        self.assertEqual(build.parse_sanitize("undefined"), "undefined")
        with self.assertRaisesRegex(build.BuildError, "separate variants"):
            build.parse_sanitize("address,undefined")
        with self.assertRaisesRegex(build.BuildError, "unknown sanitizer"):
            build.parse_sanitize("thread")


if __name__ == "__main__":
    unittest.main()
