# jstack

Joshua Li's jstack mode for [Junior](https://sentry.io/), Sentry's Slack agent.

When Joshua invokes `$jstack`, Junior switches its Linux sandbox into a Workspace that checks out this repository at `repos/jstack`. Every turn then includes the root `AGENTS.md` and the names and descriptions of the listed skills. This repository is the distilled, sandbox-safe subset of `joshuarli/usr`: instructions and engineering-method skills, with the harness, host, and fleet-specific material removed.

It is a personal configuration, not a distributable library. There is no license file.

## Layout

- `AGENTS.md` — the repository contract: purpose, skill routing, working rules, the manual-only index, and the byte budget.
- `.agents/skills/<name>/SKILL.md` — one skill per directory. `references/` and any supporting files resolve from the skill directory. A skill with `disable-model-invocation: true` and `agents/openai.yaml` policy `allow_implicit_invocation: false` is manual-only.
- `docs/performance.md` — the longer performance method linked from `AGENTS.md` and several skills.
- `scripts/check` — the contract checker.
- `scripts/sync-from-usr` — the one-way re-derivation script; `scripts/sync.list` is its allowlist; `scripts/normalize_skill.py` normalizes copied frontmatter and agent markers.
- `UPSTREAM` — the source URL and SHA.

## Derivation

Source: <https://github.com/joshuarli/usr> at `4a98f5c748d66be30b146f3d2dcc4cfcf86c8ba9`, recorded in `UPSTREAM`.

The source has 77 skill directories; [Classification](#classification) records every decision.

The `$`/`/` routing rule, the two hiding markers, the 32 KiB platform budget, and the sandbox inventory are taken from Junior's documented behavior. The repository is verified against those constraints by `scripts/check`; it cannot test Junior itself.

## Keeping in sync

```sh
sh scripts/sync-from-usr --dry-run /path/to/usr   # preview
sh scripts/sync-from-usr /path/to/usr             # copy
```

The script reads only the `keep` and `adapt` entries in `scripts/sync.list`. It copies each skill through a temporary directory, strips the `metadata` block, reduces `agents/openai.yaml` to the policy-only marker, and prints `add`, `update`, `unchanged`, or `skip adapted`. It never writes an `adapt` entry without `--force`.

It also checks provenance: a dirty source checkout fails, a HEAD that differs from `UPSTREAM` fails unless `--allow-newer` is passed, and a directory under `.agents/skills/` that is not in the list fails. A re-derivation updates `UPSTREAM`, this table, and the counts in one commit. A new skill enters only through `campaign-plan` and preflight; `scripts/sync.list` never grows silently.

## Budget

The platform cuts the loaded text at 32 KiB. `scripts/check` enforces tighter limits: `AGENTS.md` at most 8192 bytes, the parsed descriptions of listed skills at most 20480, and their sum at most 28672. At the recorded derivation the checker reports `AGENTS.md` 7201 bytes, listed descriptions 6069 bytes, and 13270 bytes total.

## Classification

The source has 77 skill directories: this repository ships 53 and drops 24. 29 of the shipped skills are manual-only. `kept` means the body is unchanged after frontmatter normalization; `adapted` means the body changed for the sandbox; `dropped` means the skill is not shipped.

### Dropped (24)

| Skill | Reason |
| --- | --- |
| `accelerate` | Multi-lane campaign steering; the sandbox has no lanes. |
| `agent-browser` | Name clash; Junior already ships this skill. |
| `agent-desktop` | macOS GUI control; the sandbox is Linux and has no desktop. |
| `audit-jstack` | Reads local session stores and dotfile tools. |
| `burn-down-the-backlog` | Depends on orchestrate, sleep, and the todo queue. |
| `campaign-winddown` | Codex closeout hook and lane worktrees. |
| `cleanup` | Host disk-pressure sweeps and owned worktrees. |
| `deslop` | Fleet deslop campaign and TODO-DESLOP format. |
| `docs-refresh` | Name clash; Junior already ships this skill. |
| `hillclimb-preflight` | Needs the experiment tool and scout lanes. |
| `linux-capsule` | Pristine Linux host and container bootstrap. |
| `opencode-resync` | OpenCode model-policy resync. |
| `orchestrate` | Model-tier lanes, a bridge, and worktree lifecycle. |
| `pi-update` | Pi release and SDK pin. |
| `refactor-dashboard-ui` | Private UI package and a local stats checkout. |
| `resume-session` | Local agent session stores. |
| `session-handoff` | Local agent session stores. |
| `sleep` | Harness scheduling and unattended-mode wrapper. |
| `standardize` | Home-directory standards and the standards CLI. |
| `stats-improve` | Local stats checkout and Cloudflare deploys. |
| `stuff-registries` | The stuff CLI and private registries. |
| `todo` | The todo CLI owns the record format and IDs. |
| `vacation` | Worktree housekeeping and lane state. |
| `webmcp` | bctl browser sessions. |

### Adapted (27)

| Skill | Change |
| --- | --- |
| `agent-first-cli` | Replaced the design-cli home-path pointer with inline rules. |
| `architect` | Removed the orchestrate link; child agents are briefed directly. |
| `audit-implicit-state-machine` | Replaced todo-CLI references with TODO.md. |
| `bench-pyramid` | Pointed the performance link at docs/performance.md. |
| `benchmark-checklist` | Pointed the performance link at docs/performance.md. |
| `blast-radius` | Removed the orchestrate link. |
| `brainstorm` | Replaced todo-skill offers with TODO.md. |
| `bug-report` | Removed the fleet fork and home-path posting policy. |
| `campaign-plan` | Replaced the orchestrate pointer; DECISIONS.md is conditional. |
| `campaign-preflight` | Replaced orchestrate and audit-jstack references with local rules. |
| `comment-cleanup` | Removed docs-refresh, todo, and mdtool references. |
| `do` | Replaced orchestrate, sleep, and standards-gate references. |
| `double-take` | Removed orchestrate and todo references. |
| `green` | Removed the sleep link; unattended work lives in AGENTS.md. |
| `make-it-fast` | Removed experiment/rustybench pointers; fixed the performance link. |
| `optimize-ci` | Removed the fleet-learning paragraph. |
| `refactor-web-ui` | Replaced the browser CLI command and private UI package. |
| `review` | Removed orchestrate and standards-gate references. |
| `rust-cli-lexopt` | Replaced the design-cli home-path standard with inline rules. |
| `simplify` | Pointed the performance link at docs/performance.md. |
| `single-source-of-truth` | Removed the mdtool branch. |
| `status` | Replaced the home-repos lookup with sibling checkouts. |
| `test-pyramid` | Fixed both performance links to docs/performance.md. |
| `ultrareview` | Replaced audit-jstack, docs-refresh, standards, and orchestrate references. |
| `ultratriage` | Replaced todo, orchestrate, and burn-down references with TODO.md. |
| `upgrade` | Removed the standards-file parenthetical. |
| `yea` | Replaced the todo-skill reference with TODO.md. |

### Kept (26)

Unchanged beyond frontmatter normalization: `api-surface-and-module-boundaries`, `audit-metrics`, `be-ambitious`, `create-verification-skill`, `dead-code-archaeology`, `deduplicate`, `delete`, `eli5`, `git-history-trim`, `hurry-up`, `in-your-own-words`, `isolate-effects`, `jank-audit`, `make-code-search-a-reliable-navigation-boundary`, `make-invalid-states-unrepresentable`, `refactor-benchmarks`, `reference-parity`, `root-cause`, `rust-hash`, `rust-tui-handroll`, `scrub`, `self-contained-prompt`, `technical-writing`, `test-audit`, `typing-audit`, `unslop`.

## Decisions to check

- **Classification.** Drop when a load-bearing procedure needs a named harness, a local-only tool, a home path, session transcripts, model-tier routing, or a service the sandbox lacks; adapt when the body is portable and the edits are names, links, or a few procedure lines; keep when the body works after frontmatter normalization. A tie goes to drop.
- **Normalization.** Every copied skill loses `metadata.opencode/*` keys. Every `agents/openai.yaml` is reduced to the policy-only marker. No other harness-specific files ship under `agents/`.
- **Manual-only.** 29 skills keep both hiding markers. Their one-line index is in `AGENTS.md`; a person can name a skill with `$<name>` or `/<name>` and Junior reads the file.
- **No `SKILLS.md`.** The `AGENTS.md` index and this section replace the source guide.
- **No standards mirror.** `usr`'s coding standards, `design-cli`, and the campaign reference are not shipped. The affected skills state the rules they need inline or defer to the target repository's standards.
- **No new skills.** Every shipped procedure comes from `usr`. A new skill enters only through `campaign-plan` and preflight.
- **Checker scope.** The forbidden-token rule covers the files Junior may act on: `AGENTS.md`, `UPSTREAM`, `docs/**`, the skills, `sync.list`, and workflows. The README is excluded because it must name the dropped harnesses; `scripts/check` is excluded because it contains the patterns.
- **Publishing.** The repository is public, and `usr` is read-only.

## Checks

```sh
python3 scripts/check
sh scripts/sync-from-usr --dry-run /path/to/usr
```

`scripts/check` prints one line per rule and `check: ok`, or `fail <rule> <file>:<line>` per failure and exits 1. CI runs it on push and pull request. The sync dry run should report 26 unchanged, 27 skipped, and no updates.
