#!/usr/bin/env python3
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Self

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "scripts/check"
STANDARDS = ROOT / "scripts/standards"
WORK = ROOT / ".work/tmp"

STANDARD = """+++
name = "fixture"
summary = "s"

[[trigger]]
paths = ["*.py"]

[examples]
match = ["a.py"]
+++

# Fixture

## Code
"""

WORKFLOW = """name: check
on: push
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - run: true
"""

SKILL = """---
name: {name}
description: "{description}"
---

# {name}
"""

MANUAL_SKILL = """---
name: {name}
description: "{description}"
disable-model-invocation: true
---

# {name}
"""

POLICY = "policy:\n  allow_implicit_invocation: false\n"


class Fixture:
    def __init__(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=WORK)
        self.root = Path(self.tmp.name) / "root"
        self.root.mkdir()
        self.git("init", "--quiet")
        self.write("AGENTS.md", "# Fixture\n\n## Skills\n")
        self.write("UPSTREAM", "https://example.invalid/usr\n" + "0" * 40 + "\n")
        self.write("scripts/sync.list", "")
        self.write("scripts/standards.list", "keep fixture\n")
        self.write("scripts/clis.list", "")
        self.write("scripts/vendor.list", "")
        shutil.copyfile(STANDARDS, self.root / "scripts/standards")
        self.write(".agents/standards/fixture.md", STANDARD)
        self.write(".github/workflows/check.yml", WORKFLOW)
        self.write("docs/guide.md", "guide\n")

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.tmp.cleanup()

    def path(self, name: str) -> Path:
        return self.root / name

    def git(self, *args: str) -> None:
        subprocess.run(("git", *args), cwd=self.root, check=True, capture_output=True)

    def write(self, name: str, text: str) -> None:
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def read(self, name: str) -> str:
        return self.path(name).read_text()

    def append(self, name: str, text: str) -> None:
        self.write(name, self.read(name) + text)

    def skill(self, name: str, text: str) -> None:
        self.write(f".agents/skills/{name}/SKILL.md", text)

    def check(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            (sys.executable, str(CHECK), "--root", str(self.root), *args),
            capture_output=True,
            text=True,
            check=False,
        )


class CheckTests(unittest.TestCase):
    def assert_fails(self, fixture: Fixture, rule: str, detail: str | None = None) -> None:
        result = fixture.check()
        self.assertNotEqual(0, result.returncode)
        self.assertIn(f"fail {rule} ", result.stderr)
        if detail is not None:
            self.assertIn(detail, result.stderr)

    def test_valid_fixture_passes(self) -> None:
        with Fixture() as fixture:
            result = fixture.check()
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("check: ok", result.stdout)

    def test_public_check_uses_staged_content_without_echoing_it(self) -> None:
        with Fixture() as fixture:
            fixture.write("notes.txt", "-----BEGIN OPENSSH PRIVATE KEY-----\nsynthetic body\n")
            fixture.git("add", "--", "notes.txt")
            fixture.write("notes.txt", "sanitized working copy\n")

            result = fixture.check()
            self.assertEqual(1, result.returncode)
            self.assertIn("fail public-tree notes.txt:", result.stderr)
            self.assertNotIn("synthetic body", result.stdout + result.stderr)
            self.assertNotIn("BEGIN OPENSSH", result.stdout + result.stderr)

            fixture.git("add", "--", "notes.txt")
            self.assertEqual(0, fixture.check().returncode)

    def test_public_check_rejects_staged_dotenv_and_allows_example(self) -> None:
        with Fixture() as fixture:
            fixture.write("config/.env.local", "TOKEN=fake-value\n")
            fixture.write("config/.env.example", "TOKEN=\n")
            fixture.git("add", "--", "config/.env.example")
            self.assertEqual(0, fixture.check().returncode)

            fixture.git("add", "--", "config/.env.local")
            self.assert_fails(fixture, "public-tree", "config/.env.local")

    def test_token_in_each_covered_file(self) -> None:
        cases = {
            "AGENTS.md": "\nopencode\n",
            "UPSTREAM": "https://example.invalid/opencode\n" + "0" * 40 + "\n",
            "docs/guide.md": "opencode\n",
            ".agents/skills/token/SKILL.md": SKILL.format(name="token", description="d") + "\nopencode\n",
            ".agents/standards/fixture.md": STANDARD + "\nopencode\n",
            ".github/workflows/check.yml": WORKFLOW + "# opencode\n",
            "scripts/sync.list": "# opencode\n",
            "scripts/standards.list": "# opencode\n",
            "scripts/clis.list": "# opencode\n",
        }
        for name, content in cases.items():
            with self.subTest(name=name), Fixture() as fixture:
                if name == "UPSTREAM":
                    fixture.write(name, content)
                elif name == ".agents/skills/token/SKILL.md":
                    fixture.skill("token", content)
                    fixture.write("scripts/sync.list", "keep token\n")
                else:
                    fixture.append(name, content)
                self.assert_fails(fixture, "tokens", "opencode")

    def test_budget_agents(self) -> None:
        with Fixture() as fixture:
            fixture.append("AGENTS.md", "x" * 8192)
            self.assert_fails(fixture, "budget", "AGENTS.md")

    def test_budget_descriptions(self) -> None:
        with Fixture() as fixture:
            fixture.skill("large", SKILL.format(name="large", description="x" * 20481))
            fixture.write("scripts/sync.list", "keep large\n")
            self.assert_fails(fixture, "budget", "listed descriptions")

    def test_broken_link(self) -> None:
        with Fixture() as fixture:
            fixture.append("AGENTS.md", "[missing](missing.md)\n")
            self.assert_fails(fixture, "links", "missing.md")

    def test_reserved_skill_name(self) -> None:
        with Fixture() as fixture:
            fixture.skill("agent-browser", SKILL.format(name="agent-browser", description="d"))
            fixture.write("scripts/sync.list", "keep agent-browser\n")
            self.assert_fails(fixture, "names", "agent-browser")

    def test_hiding_markers_disagree(self) -> None:
        with Fixture() as fixture:
            fixture.skill("manual", MANUAL_SKILL.format(name="manual", description="d"))
            fixture.write("scripts/sync.list", "keep manual\n")
            self.assert_fails(fixture, "hiding", "must agree")

    def test_manual_index(self) -> None:
        with Fixture() as fixture:
            fixture.skill("manual", MANUAL_SKILL.format(name="manual", description="d"))
            fixture.write(".agents/skills/manual/agents/openai.yaml", POLICY)
            fixture.write("scripts/sync.list", "keep manual\n")
            self.assert_fails(fixture, "index", "missing from the index")
            fixture.append("AGENTS.md", "- `manual`: test skill\n")
            result = fixture.check()
            self.assertEqual(0, result.returncode, result.stderr)

    def test_index_names_non_manual_skill(self) -> None:
        with Fixture() as fixture:
            fixture.append("AGENTS.md", "- `manual`: test skill\n")
            self.assert_fails(fixture, "index", "not manual-only")

    def test_sync_list_missing_skill(self) -> None:
        with Fixture() as fixture:
            fixture.write("scripts/sync.list", "keep ghost\n")
            self.assert_fails(fixture, "sync", "missing skill directory")

    def test_unlisted_skill(self) -> None:
        with Fixture() as fixture:
            fixture.skill("extra", SKILL.format(name="extra", description="d"))
            self.assert_fails(fixture, "sync", "not in sync.list")

    def test_unlisted_standard(self) -> None:
        with Fixture() as fixture:
            fixture.write(".agents/standards/extra.md", STANDARD.replace('"fixture"', '"extra"'))
            self.assert_fails(fixture, "standards", "not in standards.list")

    def test_standards_validator_failure(self) -> None:
        with Fixture() as fixture:
            fixture.write(".agents/standards/fixture.md", STANDARD.replace('"a.py"', '"notes.md"'))
            self.assert_fails(fixture, "standards", "should match")

    def test_unlisted_executable(self) -> None:
        with Fixture() as fixture:
            path = fixture.path("scripts/rogue")
            path.write_text("#!/bin/sh\n")
            path.chmod(0o755)
            self.assert_fails(fixture, "clis", "executable is not in clis.list")

    def test_todo_is_rejected(self) -> None:
        with Fixture() as fixture:
            path = fixture.path("scripts/todo")
            path.write_text("#!/bin/sh\n")
            path.chmod(0o755)
            fixture.write("scripts/clis.list", "todo -\n")
            self.assert_fails(fixture, "clis", "todo is deliberately not shipped")

    def test_vendored_file_must_match_its_pin(self) -> None:
        with Fixture() as fixture:
            fixture.write("scripts/lib.py", "VALUE = 1\n")
            pinned = hashlib.sha256(b"VALUE = 1\n").hexdigest()
            fixture.write("scripts/vendor.list", f"lib.py example/lib {'0' * 40} lib.py {pinned}\n")
            self.assertEqual(0, fixture.check().returncode)
            fixture.write("scripts/lib.py", "VALUE = 2\n")
            self.assert_fails(fixture, "vendor", "differs from the pinned upstream copy")
            fixture.path("scripts/vendor.list").unlink()
            self.assert_fails(fixture, "vendor", "missing vendor.list")

    def test_unpinned_action(self) -> None:
        with Fixture() as fixture:
            fixture.append(".github/workflows/check.yml", "      - uses: actions/checkout@v4\n")
            self.assert_fails(fixture, "pins", "not pinned to a commit SHA")

    def test_bad_upstream(self) -> None:
        with Fixture() as fixture:
            fixture.write("UPSTREAM", "https://example.invalid/usr\nnot-a-sha\n")
            self.assert_fails(fixture, "upstream")

    def test_frontmatter_rejects_unknown_key(self) -> None:
        with Fixture() as fixture:
            skill = SKILL.format(name="bad", description="d").replace('description: "d"', 'license: "x"')
            fixture.skill("bad", skill)
            fixture.write("scripts/sync.list", "keep bad\n")
            self.assert_fails(fixture, "frontmatter", "not allowed")


if __name__ == "__main__":
    unittest.main()
