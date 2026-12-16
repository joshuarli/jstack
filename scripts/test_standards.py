#!/usr/bin/env python3
import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import ModuleType
from typing import override
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts/standards"
STANDARDS = ROOT / ".agents/standards"
WORK = ROOT / ".work/tmp"


def load_cli() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("standards_cli", str(CLI))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    loader.exec_module(module)
    return module


standards = load_cli()


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ("git", *args), cwd=self.root, check=True, capture_output=True, text=True
        ).stdout

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "c")


def run(*args: str, cwd: Path, directory: Path = STANDARDS) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        (sys.executable, "-I", str(CLI), "--dir", str(directory), *args),
        cwd=cwd, capture_output=True, text=True, check=False,
    )


def selected(result: subprocess.CompletedProcess[str]) -> set[str]:
    assert result.returncode == 0, result.stderr
    return {item["name"] for item in json.loads(result.stdout)}


class PathTests(unittest.TestCase):
    def test_gitignore_semantics(self) -> None:
        cases = [
            ("*.sh", "a/b/x.sh", True),
            ("*.sh", "x.shx", False),
            ("/build.sh", "build.sh", True),
            ("/build.sh", "a/build.sh", False),
            ("**/src/main.rs", "src/main.rs", True),
            ("**/src/main.rs", "a/b/src/main.rs", True),
            ("bin/", "x/bin/tool", True),
            ("bin/", "bin", False),
            ("?.py", "a.py", True),
            ("?.py", "ab.py", False),
        ]
        for pattern, path, expected in cases:
            with self.subTest(pattern=pattern, path=path):
                self.assertEqual(expected, standards.paths_match([standards.compile_path(pattern)], path)[0])

    def test_last_matching_pattern_wins(self) -> None:
        patterns = [standards.compile_path(p) for p in ("*", "!*.md", "keep.md")]
        self.assertEqual((False, "!*.md"), standards.paths_match(patterns, "docs/a.md"))
        self.assertEqual((True, "keep.md"), standards.paths_match(patterns, "docs/keep.md"))


class SelectTests(unittest.TestCase):
    @override
    def setUp(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=WORK)
        self.repo = Repo(Path(self.tmp.name) / "repo")
        self.repo.write("app.py", "def f():\n    return 1\n")
        self.repo.write("src/app.ts", "export const value = 1;\n")
        self.repo.write("README.md", "hello\n")
        self.repo.commit()

    @override
    def tearDown(self) -> None:
        self.tmp.cleanup()

    def select(self, *args: str) -> set[str]:
        return selected(run("select", "--json", *args, cwd=self.repo.root))

    def test_clean_tree_selects_nothing(self) -> None:
        self.assertEqual(set(), self.select())

    def test_added_content_selects_its_standard(self) -> None:
        self.repo.write("app.py", "def f():\n    return 1\n\nsubprocess.run(cmd, shell=True)\n")
        self.assertIn("security", self.select())

    def test_unchanged_content_does_not_select(self) -> None:
        self.repo.write("app.py", "subprocess.run(cmd, shell=True)\n")
        self.repo.commit()
        self.repo.write("app.py", "subprocess.run(cmd, shell=True)\nprint('more')\n")
        self.assertNotIn("security", self.select())

    def test_base_includes_committed_changes(self) -> None:
        self.repo.write("app.py", "subprocess.run(cmd, shell=True)\n")
        self.repo.commit()
        self.assertIn("security", self.select("--base", "HEAD~1"))

    def test_tree_selects_by_path(self) -> None:
        self.assertIn("typescript", self.select("--tree"))

    def test_actions_and_prek_select_their_respective_inputs(self) -> None:
        self.repo.write(".github/workflows/ci.yml", "name: ci\n")
        self.repo.write(".github/dependabot.yml", "version: 2\n")
        self.repo.write(".pre-commit-config.yaml", "repos: []\n")
        self.assertEqual({"executable-contracts", "github-actions", "prek", "python", "python-typing", "typescript"}, self.select("--tree"))
        self.assertEqual({"github-actions"}, self.select("--", ".github/dependabot.yml"))
        self.assertEqual({"prek"}, self.select("--", ".pre-commit-config.yaml"))

    def test_explicit_file_selects_whole_content(self) -> None:
        self.assertEqual({"typescript"}, self.select("src/app.ts"))

    def test_pure_rename_selects_path_only(self) -> None:
        self.repo.write("lib/old.py", "import subprocess\n\ndef run(cmd):\n    subprocess.run(cmd, shell=True)\n")
        self.repo.commit()
        self.repo.git("mv", "lib/old.py", "lib/new.py")
        selected = self.select("--base", "HEAD")
        self.assertIn("python", selected)
        self.assertNotIn("security", selected)
        self.assertNotIn("lifecycle-concurrency", selected)

    def test_rename_with_added_content_selects_content(self) -> None:
        self.repo.write("lib/old.py", "def run(cmd):\n    return cmd\n")
        self.repo.commit()
        self.repo.git("mv", "lib/old.py", "lib/new.py")
        self.repo.write("lib/new.py", "def run(cmd):\n    return cmd\n\nsubprocess.run(cmd, shell=True)\n")
        self.assertIn("security", self.select("--base", "HEAD"))


class ResolveTests(unittest.TestCase):
    def resolve(self, *args: str, directory: Path = STANDARDS) -> subprocess.CompletedProcess[str]:
        return run("resolve", *args, cwd=ROOT, directory=directory)

    def test_spaces_hyphens_and_case_resolve_to_one_standard(self) -> None:
        variants = (["github", "actions"], ["github-actions"], ["GitHub_Actions"], ["githubactions"], ["actions"])
        for variant in variants:
            with self.subTest(variant=variant):
                result = self.resolve(*variant)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertTrue(result.stdout.startswith("github-actions\t"), result.stdout)

    def test_ci_resolves_to_github_actions_in_json(self) -> None:
        result = self.resolve("--json", "CI")
        self.assertEqual(0, result.returncode, result.stderr)
        names = {item["name"] for item in json.loads(result.stdout)}
        self.assertEqual({"github-actions"}, names)

    def test_nodejs_names_resolve_to_node_not_typescript(self) -> None:
        for variant in (["nodejs"], ["Node.js"], ["nodejs/typescript"], ["node", "typescript"]):
            with self.subTest(variant=variant):
                result = self.resolve(*variant)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertTrue(result.stdout.startswith("node\t"), result.stdout)

    def test_unknown_name_fails_with_available_names(self) -> None:
        result = self.resolve("no-such-standard-xyz")
        self.assertEqual(2, result.returncode)
        self.assertIn("github-actions", result.stderr)

    def test_shared_token_fails_as_ambiguous(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK) as directory:
            root = Path(directory)
            for name in ("demo-alpha", "demo-beta"):
                (root / f"{name}.md").write_text(
                    "+++\n"
                    f'name = "{name}"\n'
                    'summary = "s"\n'
                    "[[trigger]]\n"
                    'paths = ["*.py"]\n'
                    "[examples]\n"
                    'match = ["app.py"]\n'
                    "+++\n"
                    "# Fixture\n\n"
                    "## Code\n"
                )
            result = self.resolve("demo", directory=root)
            self.assertEqual(2, result.returncode)
            self.assertIn("several standards", result.stderr)


class CheckTests(unittest.TestCase):
    @override
    def setUp(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=WORK)
        self.directory = Path(self.tmp.name)

    @override
    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_repository_standards_are_valid(self) -> None:
        result = run("check", cwd=ROOT)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("standards ok", result.stdout)

    def test_invalid_example_fails_closed(self) -> None:
        (self.directory / "fixture.md").write_text(
            "+++\n"
            'name = "fixture"\n'
            'summary = "s"\n'
            '[[trigger]]\n'
            'paths = ["*.py"]\n'
            "[examples]\n"
            'match = ["notes.md"]\n'
            "+++\n"
            "# Fixture\n\n"
            "## Code\n"
        )
        result = run("check", cwd=ROOT, directory=self.directory)
        self.assertEqual(1, result.returncode)
        self.assertIn("should match", result.stderr)

    def test_missing_code_section_fails_closed(self) -> None:
        (self.directory / "fixture.md").write_text(
            "+++\n"
            'name = "fixture"\n'
            'summary = "s"\n'
            '[[trigger]]\n'
            'paths = ["*.py"]\n'
            "[examples]\n"
            'match = ["app.py"]\n'
            "+++\n"
            "# Fixture\n"
        )
        result = run("check", cwd=ROOT, directory=self.directory)
        self.assertEqual(1, result.returncode)
        self.assertIn("## Code", result.stderr)

    def test_list_names_every_standard(self) -> None:
        result = run("list", "--json", cwd=ROOT)
        self.assertEqual(0, result.returncode, result.stderr)
        expected = {
            line.split()[1]
            for line in (ROOT / "scripts/standards.list").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertEqual(expected, {standard["name"] for standard in json.loads(result.stdout)})


class SyncTests(unittest.TestCase):
    def test_force_updates_adapted_standard_and_preserves_local_standard(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK) as directory:
            root = Path(directory)
            source = Repo(root / "usr")
            prefix = "dotfiles/base/.agents"
            source.write(f"{prefix}/skills/.keep", "")
            source.write(f"{prefix}/standards/mirrored.md", "new upstream rule\n")
            source.write(f"{prefix}/standards/prek.md", "upstream hook rule\n")
            source.commit()

            destination = Repo(root / "jstack")
            destination.write("UPSTREAM", f"https://example.invalid/usr\n{source.git('rev-parse', 'HEAD')}")
            destination.write("scripts/sync.list", "")
            destination.write("scripts/standards.list", "adapt mirrored\nlocal prek\n")
            destination.write(".agents/standards/mirrored.md", "old adapted rule\n")
            destination.write(".agents/standards/prek.md", "jstack hook rule\n")
            script = destination.root / "scripts/sync-from-usr"
            shutil.copyfile(ROOT / "scripts/sync-from-usr", script)
            mirrored = destination.root / ".agents/standards/mirrored.md"
            local = destination.root / ".agents/standards/prek.md"

            for options, expected in (
                (("--force", "--dry-run"), "old adapted rule\n"),
                (("--force",), "new upstream rule\n"),
            ):
                with self.subTest(options=options):
                    result = subprocess.run(
                        ("sh", str(script), *options, str(source.root)),
                        cwd=destination.root, capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertEqual(expected, mirrored.read_text(encoding="utf-8"))
                    self.assertEqual("jstack hook rule\n", local.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
