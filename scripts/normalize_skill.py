#!/usr/bin/env python3
import re
import sys
from pathlib import Path


def normalize(skill: Path) -> None:
    skill_md = skill / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return
    lines = match.group(1).splitlines()
    kept: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if re.match(r"^metadata:\s*$", line):
            index += 1
            keys: list[str] = []
            while index < len(lines) and (lines[index].startswith(" ") or lines[index].startswith("\t")):
                entry = lines[index].strip()
                if ":" in entry:
                    keys.append(entry.split(":", 1)[0])
                index += 1
            bad = [key for key in keys if not key.startswith("opencode/")]
            if bad:
                raise ValueError(f"{skill_md}: metadata has keys outside opencode/: {', '.join(bad)}")
            continue
        kept.append(line)
        index += 1
    with skill_md.open("w", encoding="utf-8") as handle:
        handle.write("---\n" + "\n".join(kept) + "\n---\n" + text[match.end():])


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: normalize_skill.py SKILL_DIRECTORY", file=sys.stderr)
        return 2
    try:
        normalize(Path(sys.argv[1]))
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
