# Derivation from usr

[UPSTREAM](../UPSTREAM) pins the source checkout. The [skill allowlist](../scripts/sync.list), [standard allowlist](../scripts/standards.list), and [CLI allowlist](../scripts/clis.list) record what ships. Read the shipped file for its current rules.

- `keep` copies the upstream file or skill, with skill metadata normalized by [normalize_skill.py](../scripts/normalize_skill.py). The normalizer retains the frontmatter hiding flag and reduces the Codex agent marker to its policy.
- `adapt` preserves jstack's changes by default. Sync can copy missing entries. Use `--force` only when replacing the local adaptation is intentional.
- `local` is for jstack-owned standards. Sync requires the file and skips it even with `--force`.

Adapt rules that can work with Junior's tools and the target repository's stack. Omit procedures that require an unavailable host tool, another harness, private session stores, or duplicate a skill Junior already provides. Route new skills through [campaign planning](../.agents/skills/campaign-plan/SKILL.md) and [preflight](../.agents/skills/campaign-preflight/SKILL.md).

Use a clean source checkout at the revision in `UPSTREAM`. Preview the changes before copying.

```sh
sh scripts/sync-from-usr --dry-run /path/to/usr
sh scripts/sync-from-usr /path/to/usr
```

At the pinned revision the preview should report no additions or updates. For a re-derivation, pass `--allow-newer` and update `UPSTREAM` and the affected allowlists together. Run `sh scripts/sync-from-usr --help` for options.

The [vendor list](../scripts/vendor.list) pins the standard-library modules that the CLIs import from other repositories, by repository, revision, source path, and SHA-256. The [contract checker](../scripts/check) fails when a vendored copy differs from its pin. To update one, copy the file from a clean checkout at the new revision, then record the revision and digest together:

```sh
git -C /path/to/stuff show REV:repomod/ghapi.py > scripts/ghapi.py
shasum -a 256 scripts/ghapi.py
```

Keep the Python `standards` CLI; do not adopt the XSH replacement on a resync. Upstream replaced `tools/standards/standards.py` with `standards.xsh` and removed the Python fallback, but the Junior sandbox provisions Python 3.14 and no XSH runtime (see [Junior Workspace runtime](junior-runtime.md)), and shipped CLIs run in target repositories. `scripts/standards` therefore stays a local executable (`-` in [clis.list](../scripts/clis.list)): a resync copies no upstream source over it, its Python tests keep covering it, and new standards keep Python-compatible triggers. Port upstream selector changes by hand, as with `mdtool`. Revisit only when every runtime that runs jstack CLIs provides the pinned XSH runtime.

A shipped CLI must use the standard library, serve the target repositories, and either be read-only or write only its own record. Add its upstream path to the CLI allowlist, or use `-` for a local executable. Use GitHub issues for planned work. Keep RFCs in target repositories that already use them. Otherwise put the options and decision in the issue.

Junior accepts either hiding marker. jstack requires both and keeps the manual-only index in [AGENTS.md](../AGENTS.md) so a person can discover those skills. The [contract checker](../scripts/check) validates the index, allowlists, and instruction budget. The tighter jstack budget leaves room under [Junior's 32 KiB limit](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/repository-instructions.ts). Run `python3.14 scripts/check` for the current counts.
