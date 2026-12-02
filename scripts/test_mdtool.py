import runpy
import shlex
import subprocess
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("mdtool").resolve()
CHECKS = ["links", "anchors", "refs", "consumers", "pointers", "dups", "router", "check"]


def mdtool(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run((sys.executable, "-I", str(TOOL), *args), capture_output=True, text=True, check=False)


class MdtoolCliTests(unittest.TestCase):
    def test_commands_is_a_machine_readable_inventory(self) -> None:
        result = mdtool("commands")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(CHECKS, result.stdout.splitlines())
        self.assertEqual("", result.stderr)

    def test_help_examples_use_supported_arguments(self) -> None:
        result = mdtool("--help")
        self.assertEqual(0, result.returncode, result.stderr)
        reference, examples = result.stdout.split("\nExamples:\n", 1)
        self.assertIn("https://github.com/joshuarli/jstack", examples)
        parser = runpy.run_path(str(TOOL))["build_parser"]()
        commands = [shlex.split(line) for line in examples.splitlines() if line.startswith("  mdtool")]
        self.assertTrue(commands)
        for command in commands:
            with self.subTest(command=command):
                parser.parse_intermixed_args(command[1:])
                for argument in command[1:]:
                    if argument.startswith("--"):
                        self.assertIn(argument.split("=", 1)[0], reference)

    def test_subcommand_help_points_to_reference(self) -> None:
        for command in [*CHECKS, "commands", "selftest"]:
            with self.subTest(command=command):
                result = mdtool(command, "-h")
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn("Full reference: mdtool -h", result.stdout)

    def test_bad_invocations_return_usage_status(self) -> None:
        for args in [("anchors",), ("links", "--ignore", "ZZZ"), ("not-a-command",)]:
            with self.subTest(args=args):
                result = mdtool(*args)
                self.assertEqual(2, result.returncode, result.stderr)
                self.assertEqual("", result.stdout)
