#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import override

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts/skill-paths"
WORK = ROOT / ".work/tmp"


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")

    def git(self, *args: str) -> str:
        return subprocess.run(("git", *args), cwd=self.root, check=True, capture_output=True, text=True).stdout

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "c")


SKILLS = {
    "python-testing": 'paths: "**/test_*.py, **/conftest.py"',
    "workflows": "paths:\n  - .github/workflows/*.{yml,yaml}",
    "flow-list": "paths: [docs/**]",
    "manual": 'paths: "**/*.py"\ndisable-model-invocation: true',
    "plain": "",
}


def skill_md(name: str, extra: str) -> str:
    return f"---\nname: {name}\ndescription: {name} skill.\n{extra}\n---\n\n# {name}\n"


class SkillPathsTests(unittest.TestCase):
    @override
    def setUp(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=WORK))
        self.repo = Repo(self.tmp / "repo")
        for name, extra in SKILLS.items():
            self.repo.write(f".agents/skills/{name}/SKILL.md", skill_md(name, extra))
        self.repo.write("src/app.py", "x = 1\n")
        self.repo.write("tests/test_old.py", "def test_old(): pass\n")
        self.repo.commit()
        self.repo.git("update-ref", "refs/remotes/origin/main", "HEAD")

    @override
    def tearDown(self) -> None:
        subprocess.run(("rm", "-rf", str(self.tmp)), check=True)

    def run_cli(self, *args: str) -> list[dict[str, object]]:
        result = subprocess.run(
            (sys.executable, "-I", str(CLI), "--json", *args), cwd=self.repo.root, capture_output=True, text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return [{"skill": item["skill"], "files": item["files"]} for item in json.loads(result.stdout)]

    def test_matches_committed_staged_and_untracked_changes_since_the_merge_base(self) -> None:
        self.repo.git("checkout", "-q", "-b", "work")
        self.repo.write("tests/sub/test_new.py", "def test_new(): pass\n")
        self.repo.commit()
        self.repo.write(".github/workflows/ci.yaml", "on: push\n")
        self.repo.git("add", ".github/workflows/ci.yaml")
        self.repo.write("docs/guide/intro.md", "# Intro\n")
        self.repo.write("src/app.py", "x = 2\n")
        self.repo.git("rm", "-q", "tests/test_old.py")

        self.assertEqual(
            self.run_cli(),
            [
                {"skill": "flow-list", "files": ["docs/guide/intro.md"]},
                {"skill": "python-testing", "files": ["tests/sub/test_new.py"]},
                {"skill": "workflows", "files": [".github/workflows/ci.yaml"]},
            ],
        )

    def test_ignores_commits_on_the_base_after_the_branch_point(self) -> None:
        self.repo.git("checkout", "-q", "-b", "work")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("conftest.py", "\n")
        self.repo.commit()
        self.repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.repo.git("checkout", "-q", "work")

        self.assertEqual(self.run_cli(), [])
        self.assertEqual(self.run_cli("conftest.py"), [{"skill": "python-testing", "files": ["conftest.py"]}])

    def test_reads_extra_skill_roots(self) -> None:
        extra = self.tmp / "extra"
        (extra / "shell").mkdir(parents=True)
        (extra / "shell/SKILL.md").write_text(skill_md("shell", 'paths: "**/*.sh"'))

        self.assertEqual(self.run_cli("--skills", str(extra), "bin/run.sh"), [{"skill": "shell", "files": ["bin/run.sh"]}])


if __name__ == "__main__":
    unittest.main()
