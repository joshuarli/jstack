# junior

Joshua Li's jstack mode for [Junior](https://sentry.io/), Sentry's Slack agent.

When Joshua invokes `$jstack`, Junior switches its Linux sandbox into a Workspace that checks out this repository at `repos/junior`. Every turn then includes the root `AGENTS.md` and the names and descriptions of the listed skills. This repository is the distilled, sandbox-safe subset of `joshuarli/usr`: instructions and engineering-method skills, with the harness, host, and fleet-specific material removed.

It is a personal configuration, not a distributable library. There is no license file.

## Layout

- `AGENTS.md` — the repository contract: purpose, skill routing, working rules, the manual-only index, and the byte budget.
- `.agents/skills/<name>/SKILL.md` — one skill per directory. `references/` and any supporting files resolve from the skill directory. A skill with `disable-model-invocation: true` and `agents/openai.yaml` policy `allow_implicit_invocation: false` is manual-only.
- `docs/performance.md` — the longer performance method linked from `AGENTS.md` and several skills.
- `docs/roadmap.md` — the campaign plan and resume handoff for this repository.
- `scripts/check` — the contract checker.
- `scripts/sync-from-usr` — the one-way re-derivation script; `scripts/sync.list` is its allowlist; `scripts/normalize_skill.py` normalizes copied frontmatter and agent markers.
- `UPSTREAM` — the source URL and SHA.

## Derivation

Source: <https://github.com/joshuarli/usr> at `4a98f5c748d66be30b146f3d2dcc4cfcf86c8ba9`, recorded in `UPSTREAM`.

The source has 77 skill directories. This repository keeps or adapts 53 and drops 24. The table below records every decision. `kept` means the body is unchanged after frontmatter normalization; `adapted` means the body changed for the sandbox; `dropped` means the skill is not shipped.

The `$`/`/` routing rule, the two hiding markers, the 32 KiB platform budget, and the sandbox inventory are taken from Junior's documented behavior. The repository is verified against those constraints by `scripts/check`; it cannot test Junior itself.

## Keeping in sync

```sh
sh scripts/sync-from-usr --dry-run /path/to/usr   # preview
sh scripts/sync-from-usr /path/to/usr             # copy
```

The script reads only the `keep` and `adapt` entries in `scripts/sync.list`. It copies each skill through a temporary directory, strips the `metadata` block, reduces `agents/openai.yaml` to the policy-only marker, and prints `add`, `update`, `unchanged`, or `skip adapted`. It never writes an `adapt` entry without `--force`.

It also checks provenance: a dirty source checkout fails, a HEAD that differs from `UPSTREAM` fails unless `--allow-newer` is passed, and a directory under `.agents/skills/` that is not in the list fails. A re-derivation updates `UPSTREAM`, this table, and the counts in one commit.

## Budget

The platform cuts the loaded text at 32 KiB. `scripts/check` enforces tighter limits: `AGENTS.md` at most 8192 bytes, the parsed descriptions of listed skills at most 20480, and their sum at most 28672. At the recorded derivation the checker reports `AGENTS.md` 7330 bytes, listed descriptions 6069 bytes, and 13399 bytes total.

## Classification

| Skill | Mode | Reason |
| --- | --- | --- |
| `accelerate` | dropped | Multi-lane campaign steering; the sandbox has no lanes. |
| `agent-browser` | dropped | Name clash; Junior already ships this skill. |
| `agent-desktop` | dropped | macOS GUI control; the sandbox is Linux and has no desktop. |
| `agent-first-cli` | adapted | Replaced the design-cli home-path pointer with inline rules. |
| `api-surface-and-module-boundaries` | kept | Portable API design method; no harness or host reference. |
| `architect` | adapted | Removed the orchestrate link; child agents are briefed directly. |
| `audit-implicit-state-machine` | adapted | Replaced todo-CLI references with TODO.md. |
| `audit-jstack` | dropped | Reads local session stores and dotfile tools. |
| `audit-metrics` | kept | Portable metric audit; no harness or host reference. |
| `be-ambitious` | kept | Portable prompt-deepening method. |
| `bench-pyramid` | adapted | Pointed the performance link at docs/performance.md. |
| `benchmark-checklist` | adapted | Pointed the performance link at docs/performance.md. |
| `blast-radius` | adapted | Removed the orchestrate link. |
| `brainstorm` | adapted | Replaced todo-skill offers with TODO.md. |
| `bug-report` | adapted | Removed the fleet fork and home-path posting policy. |
| `burn-down-the-backlog` | dropped | Depends on orchestrate, sleep, and the todo queue. |
| `campaign-plan` | adapted | Replaced the orchestrate pointer; DECISIONS.md is conditional. |
| `campaign-preflight` | adapted | Replaced orchestrate and audit-jstack references with local rules. |
| `campaign-winddown` | dropped | Codex closeout hook and lane worktrees. |
| `cleanup` | dropped | Host disk-pressure sweeps and owned worktrees. |
| `comment-cleanup` | adapted | Removed docs-refresh, todo, and mdtool references. |
| `create-verification-skill` | kept | Portable verification-skill method; links a kept reference. |
| `dead-code-archaeology` | kept | Portable liveness method. |
| `deduplicate` | kept | Portable ownership method. |
| `delete` | kept | Portable removal method; links a kept skill. |
| `deslop` | dropped | Fleet deslop campaign and TODO-DESLOP format. |
| `do` | adapted | Replaced orchestrate, sleep, and standards-gate references. |
| `docs-refresh` | dropped | Name clash; Junior already ships this skill. |
| `double-take` | adapted | Removed orchestrate and todo references. |
| `eli5` | kept | Portable explanation method. |
| `git-history-trim` | kept | Portable Git history audit. |
| `green` | adapted | Removed the sleep link; unattended work lives in AGENTS.md. |
| `hillclimb-preflight` | dropped | Needs the experiment tool and scout lanes. |
| `hurry-up` | kept | Portable prioritization method. |
| `in-your-own-words` | kept | Portable restatement method. |
| `isolate-effects` | kept | Portable effects method. |
| `jank-audit` | kept | Portable product audit. |
| `linux-capsule` | dropped | Pristine Linux host and container bootstrap. |
| `make-code-search-a-reliable-navigation-boundary` | kept | Portable searchability method. |
| `make-invalid-states-unrepresentable` | kept | Portable type method. |
| `make-it-fast` | adapted | Removed experiment/rustybench pointers; fixed the performance link. |
| `opencode-resync` | dropped | OpenCode model-policy resync. |
| `optimize-ci` | adapted | Removed the fleet-learning paragraph. |
| `orchestrate` | dropped | Model-tier lanes, a bridge, and worktree lifecycle. |
| `pi-update` | dropped | Pi release and SDK pin. |
| `refactor-benchmarks` | kept | Portable benchmark method; links a kept skill. |
| `refactor-dashboard-ui` | dropped | Private UI package and a local stats checkout. |
| `refactor-web-ui` | adapted | Replaced the browser CLI command and private UI package. |
| `reference-parity` | kept | Portable parity method. |
| `resume-session` | dropped | Local agent session stores. |
| `review` | adapted | Removed orchestrate and standards-gate references. |
| `root-cause` | kept | Portable diagnosis method; the pilot kept it byte-for-byte. |
| `rust-cli-lexopt` | adapted | Replaced the design-cli home-path standard with inline rules. |
| `rust-hash` | kept | Portable Rust hash method. |
| `rust-tui-handroll` | kept | Portable Rust TUI method. |
| `scrub` | kept | Portable history PII audit. |
| `self-contained-prompt` | kept | Portable prompt method. |
| `session-handoff` | dropped | Local agent session stores. |
| `simplify` | adapted | Pointed the performance link at docs/performance.md. |
| `single-source-of-truth` | adapted | Removed the mdtool branch. |
| `sleep` | dropped | Harness scheduling and unattended-mode wrapper. |
| `standardize` | dropped | Home-directory standards and the standards CLI. |
| `stats-improve` | dropped | Local stats checkout and Cloudflare deploys. |
| `status` | adapted | Replaced the home-repos lookup with sibling checkouts. |
| `stuff-registries` | dropped | The stuff CLI and private registries. |
| `technical-writing` | kept | Portable writing method. |
| `test-audit` | kept | Portable test audit method. |
| `test-pyramid` | adapted | Fixed both performance links to docs/performance.md. |
| `todo` | dropped | The todo CLI owns the record format and IDs. |
| `typing-audit` | kept | Portable type audit method. |
| `ultrareview` | adapted | Replaced audit-jstack, docs-refresh, standards, and orchestrate references. |
| `ultratriage` | adapted | Replaced todo, orchestrate, and burn-down references with TODO.md. |
| `unslop` | kept | Portable prose rewrite method. |
| `upgrade` | adapted | Removed the standards-file parenthetical. |
| `vacation` | dropped | Worktree housekeeping and lane state. |
| `webmcp` | dropped | bctl browser sessions. |
| `yea` | adapted | Replaced the todo-skill reference with TODO.md. |

## Decisions to check

- **Classification.** Drop when a load-bearing procedure needs a named harness, a local-only tool, a home path, session transcripts, model-tier routing, or a service the sandbox lacks; adapt when the body is portable and the edits are names, links, or a few procedure lines; keep when the body works after frontmatter normalization. A tie goes to drop.
- **Normalization.** Every copied skill loses `metadata.opencode/*` keys. Every `agents/openai.yaml` is reduced to the policy-only marker. No other harness-specific files ship under `agents/`.
- **Manual-only.** 29 skills keep both hiding markers. Their one-line index is in `AGENTS.md`; a person can name a skill with `$<name>` or `/<name>` and Junior reads the file.
- **No `SKILLS.md`.** The `AGENTS.md` index and this table replace the source guide.
- **No standards mirror.** `usr`'s coding standards, `design-cli`, and the campaign reference are not shipped. The affected skills state the rules they need inline or defer to the target repository's standards.
- **No new skills.** Every shipped procedure comes from `usr`; the campaign did not invent one.
- **Checker scope.** The forbidden-token rule covers the files Junior may act on: `AGENTS.md`, `UPSTREAM`, `docs/**` except the roadmap, the skills, `sync.list`, and workflows. The README and roadmap are excluded because they must name the dropped harnesses; `scripts/check` is excluded because it contains the patterns.
- **Publishing.** The repository is public. The campaign never changed `usr`; the push is limited to this repository's `main`.

## Checks

```sh
python3 scripts/check
sh scripts/sync-from-usr --dry-run /path/to/usr
```

`scripts/check` prints one line per rule and `check: ok`, or `fail <rule> <file>:<line>` per failure and exits 1. CI runs it on push and pull request. The sync dry run should report 26 unchanged, 27 skipped, and no updates.
