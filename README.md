# jstack

Joshua Li's jstack mode for Junior, Sentry's Slack agent. The runtime lives in `~/dev/junior` and the production app configuration lives in `~/dev/junior-prod`. [Junior runtime](https://github.com/getsentry/junior) · [Junior production app](https://github.com/getsentry/junior-prod)

When Joshua invokes `$jstack`, Junior switches its Linux sandbox to a Workspace with `repos/jstack`, `repos/junior`, and `repos/junior-prod`. Junior loads the checkouts' repository instructions and skills. jstack supplies Joshua's working rules, skills, and coding standards derived from `joshuarli/usr`.

Run `$audit-jstack` in the jstack Workspace to audit its instructions and review evidence from the past seven days of Junior conversations that used it. Use `$audit-jstack past 2h` for a shorter session audit. [Audit workflow](.agents/skills/audit-jstack/SKILL.md)

See [Junior runtime and verification](docs/junior-runtime.md) for the Workspace toolchain, local development, hooks, and evals. Keep overlapping GitHub Actions and shell guidance in sync with the app's `diff-quality` references. Each copy serves readers independently. [Junior diff-quality references](https://github.com/getsentry/junior-prod/tree/main/app/skills/diff-quality/references)

It is a personal configuration, not a distributable library. There is no license file.

## Layout

- `AGENTS.md` — the repository contract: purpose, skill routing, working rules, the manual-only index, and the byte budget.
- `.agents/skills/<name>/SKILL.md` — one skill per directory. `references/` and any supporting files resolve from the skill directory. A skill with `disable-model-invocation: true` and `agents/openai.yaml` policy `allow_implicit_invocation: false` is manual-only.
- `.agents/standards/<name>.md` — one coding standard per file. TOML frontmatter declares the paths, shebangs, and added-line patterns that select it; the body's `## Code` section is the rule set.
- `docs/performance.md` — the longer performance method linked from `AGENTS.md` and several skills.
- `scripts/check` — the contract checker.
- `scripts/standards` — selects standards for a diff, tree, or file list; also validates them.
- `scripts/mdtool` — read-only audit of Markdown, MDX, reStructuredText, and the code that points at those docs.
- `scripts/clis.list` — the shipped-CLI allowlist; `scripts/check` fails on an unlisted executable.
- `scripts/sync-from-usr` — the one-way re-derivation script; `scripts/sync.list` and `scripts/standards.list` are its allowlists; `scripts/normalize_skill.py` normalizes copied frontmatter and agent markers.
- `scripts/test_check.py` — the checker tests.
- `scripts/test_standards.py` — the standards-selection tests.
- `UPSTREAM` — the source URL and SHA.

## Derivation

Source: <https://github.com/joshuarli/usr> at `4a98f5c748d66be30b146f3d2dcc4cfcf86c8ba9`, recorded in `UPSTREAM`.

The source has 77 skill directories and 22 standards; [Classification](#classification) records every decision. The standards are a portable subset of `usr`'s `dotfiles/base/.agents/standards`; the source's fleet stack, home paths, and unavailable tools are removed or replaced with the target repository's own. The selector and `scripts/mdtool` are adapted from `usr`'s `tools/` at the same SHA, with the reviewer worktree and PostToolUse hook omitted because the sandbox has no `worktree-retire` and the `review` skill owns reviews.

The `$`/`/` routing rule, the two hiding markers, the 32 KiB platform budget, and the sandbox inventory are taken from Junior's documented behavior. The repository is verified against those constraints by `scripts/check`; it cannot test Junior itself.

## Keeping in sync

```sh
sh scripts/sync-from-usr --dry-run /path/to/usr   # preview
sh scripts/sync-from-usr /path/to/usr             # copy
```

The script copies `keep` and `adapt` entries from `scripts/sync.list` and `scripts/standards.list`. It normalizes skill metadata and prints whether each entry was added, updated, unchanged, or skipped. Use `--force` to refresh adapted entries. The `local` mode in `scripts/standards.list` keeps a jstack-owned standard out of sync, including when `--force` is used.

It also checks provenance: a dirty source checkout fails, a HEAD that differs from `UPSTREAM` fails unless `--allow-newer` is passed, and a skill directory or standard file that is not in its list fails. A re-derivation updates `UPSTREAM`, this table, and the counts in one commit. A new skill enters only through `campaign-plan` and preflight; neither list grows silently.

## Budget

The platform cuts the loaded text at 32 KiB. `scripts/check` enforces tighter limits: `AGENTS.md` at most 8192 bytes, the parsed descriptions of listed skills at most 20480, and their sum at most 28672. Run `scripts/check` for the current counts.

## Classification

The source has 77 skill directories. jstack ships 52 and drops 25. `kept` means the body is unchanged after frontmatter normalization. `adapted` means the body changed for the sandbox. `dropped` means the skill is absent.

### Dropped (25)

| Skill | Reason |
| --- | --- |
| `accelerate` | Multi-lane campaign steering; the sandbox has no lanes. |
| `agent-browser` | Name clash; Junior already ships this skill. |
| `agent-desktop` | macOS GUI control; the sandbox is Linux and has no desktop. |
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
| `rust-cli-lexopt` | No Rust in the target repositories. |
| `rust-hash` | No Rust in the target repositories. |
| `rust-tui-handroll` | No Rust in the target repositories. |
| `session-handoff` | Local agent session stores. |
| `sleep` | Harness scheduling and unattended-mode wrapper. |
| `stats-improve` | Local stats checkout and Cloudflare deploys. |
| `stuff-registries` | The stuff CLI and private registries. |
| `todo` | The todo CLI owns the record format and IDs. |
| `vacation` | Worktree housekeeping and lane state. |
| `webmcp` | bctl browser sessions. |

### Adapted (29)

| Skill | Change |
| --- | --- |
| `agent-first-cli` | Replaced the design-cli home-path pointer with inline rules. |
| `architect` | Removed the orchestrate link; child agents are briefed directly. |
| `audit-implicit-state-machine` | Replaced todo-CLI references with GitHub issues. |
| `audit-jstack` | Uses Junior conversation tools and verifies jstack Workspace use within a seven-day default window. |
| `bench-pyramid` | Pointed the performance link at docs/performance.md. |
| `benchmark-checklist` | Pointed the performance link at docs/performance.md. |
| `blast-radius` | Removed the orchestrate link. |
| `brainstorm` | Replaced todo-skill offers with GitHub issues. |
| `bug-report` | Removed the fleet fork and home-path posting policy. |
| `campaign-plan` | Replaced the orchestrate pointer; DECISIONS.md is conditional. |
| `campaign-preflight` | Replaced orchestrate and audit-jstack references with local rules. |
| `comment-cleanup` | Removed docs-refresh and mdtool references; a deferred task becomes an issue. |
| `do` | Replaced orchestrate, sleep, and standards-gate references. |
| `double-take` | Removed orchestrate references; findings become issues. |
| `green` | Removed the sleep link; unattended work lives in AGENTS.md. |
| `make-it-fast` | Removed experiment/rustybench pointers; fixed the performance link. |
| `optimize-ci` | Removed the fleet-ranking, `repomod`, and owned-tool sections; the advice is single-repository and `gh`-based. |
| `refactor-web-ui` | Replaced the browser CLI command and private UI package. |
| `review` | Removed orchestrate and standards-gate references. |
| `scrub` | Replaced TODO.md and RFC reads with the repository's issues and RFCs. |
| `simplify` | Pointed the performance link at docs/performance.md. |
| `single-source-of-truth` | Removed the mdtool branch. |
| `standardize` | Uses the jstack selector and standards in the target checkout. Applies whole-repository adoption, including GitHub Actions and prek. |
| `status` | Replaced the home-repos lookup with sibling checkouts; reads the open issues. |
| `test-pyramid` | Fixed both performance links to docs/performance.md. |
| `ultrareview` | Replaced audit-jstack, docs-refresh, standards, and orchestrate references; findings are GitHub issues. |
| `ultratriage` | Replaced todo, orchestrate, and burn-down references with GitHub issues. |
| `upgrade` | Removed the standards-file parenthetical. |
| `yea` | Replaced the todo-skill reference with GitHub issues. |

### Kept (23)

Unchanged beyond frontmatter normalization: `api-surface-and-module-boundaries`, `audit-metrics`, `be-ambitious`, `create-verification-skill`, `dead-code-archaeology`, `deduplicate`, `delete`, `eli5`, `git-history-trim`, `hurry-up`, `in-your-own-words`, `isolate-effects`, `jank-audit`, `make-code-search-a-reliable-navigation-boundary`, `make-invalid-states-unrepresentable`, `refactor-benchmarks`, `reference-parity`, `root-cause`, `self-contained-prompt`, `technical-writing`, `test-audit`, `typing-audit`, `unslop`.

### Standards

The source has 22 standards. jstack ships 11 from `usr` and two local standards. `kept` means the rule set is unchanged. `adapted` means the body changed for the target repositories. `dropped` means the standard is absent.

| Standard | Mode | Change or reason |
| --- | --- | --- |
| `python` | kept | Applies to the scripts in this repository and in the target repositories. |
| `shell` | kept | Applies to the scripts and workflows in this repository. |
| `cli-interrupt` | adapted | Replaced the `design-cli` pointer with the repository's CLI rules. |
| `durable-state` | adapted | Excluded `.gitattributes` and Git ignore files from the broad content trigger. |
| `error-model` | adapted | Excluded `.gitattributes` and Git ignore files from the broad content trigger. |
| `github-actions` | adapted | Uses SHA pins or verified workflow lockfiles and adds whole-repository zizmor and prek adoption. |
| `prek` | local | Defines the hook configuration baseline and GitHub Actions hooks. |
| `python-typing` | local | Provisional. Requires ty 1.0 or later with every rule at error; getsentry/sentry and getsentry/getsentry keep mypy. |
| `lifecycle-concurrency` | adapted | Excluded `.gitattributes` and Git ignore files from the broad content trigger. |
| `os-boundaries` | adapted | Replaced the fleet `platform` pointer with the repository's declared targets. |
| `portability` | adapted | Removed the `platform` pointer and the `~/Library` example, which the token rule rejects. |
| `security` | adapted | Excluded `.gitattributes` and Git ignore files from the broad content trigger. |
| `typescript` | adapted | Removed the fleet Effect, Solid, tsrs, Vite, and Stuff policy; kept the language rules and the pnpm/Oxlint/Vitest/Playwright practice that Junior uses. |
| `css` | dropped | The Junior dashboard owns Tailwind and accessibility; this standard says no utility framework and puts accessibility out of scope. |
| `design-cli` | dropped | Home-directory CLI conventions and the `owned-tools` pointer. |
| `effect` | dropped | Junior does not use Effect. |
| `owned-concurrency` | dropped | `usr`'s owned-thread primitive has no Junior equivalent. |
| `platform` | dropped | The fleet's Linux and macOS support matrix does not govern Junior. |
| `rust` | dropped | No Rust in the target repositories. |
| `rust-api` | dropped | No Rust in the target repositories. |
| `unsafe-rust` | dropped | No Rust in the target repositories. |
| `zig` | dropped | No Zig in the target repositories. |
| `swift` | dropped | The iOS client is not part of a jstack working session. |
| `solid` | dropped | The Junior dashboard uses React. |

### CLIs

Two `usr` CLIs ship: `scripts/standards` and `scripts/mdtool`. Both read the repository they run in, so a sibling checkout uses `../jstack/scripts/<name>`. `mdtool` is read-only, uses only the standard library and read-only git, and carries 86 embedded tests (`scripts/mdtool selftest`).

The rule for a new CLI: it must be read-only or write only its own record, use the standard library, serve every target repository, and not contradict that repository's own instructions. Add it to `scripts/clis.list` with its `usr` source, or `-` for a local CLI; `scripts/check` fails on an executable in `scripts/` that the list omits. Adding `todo` is a hard failure, not just a missing entry.

| CLI | Reason not shipped |
| --- | --- |
| `todo` | The target repositories track planned work in GitHub issues, not `TODO.md`; a `TODO.md` backlog would contradict them. |
| `fastermod` | A host binary; the sandbox does not build it. |
| `worktree-create`, `worktree-remove`, `worktree-retire` | The sandbox uses `.work/wt`; it has no leases or reachable-commit check. |
| `decide` | Subagent tier routing; jstack has no lanes or model bridge. |
| `git-review` | The `review` skill owns reviews. |
| `jactionlint` | A binary; the `github-actions` standard states the rules it would check. |
| `stats`, `stuff`, `experiment`, `muse`, `bctl`, `session-inspect`, `cleanup-sessions` | Host, fleet, harness, or local session store. |

## Decisions to check

- **Classification.** Drop when a load-bearing procedure needs a named harness, a local-only tool, a home path, session transcripts, model-tier routing, or a service the sandbox lacks; adapt when the body is portable and the edits are names, links, or a few procedure lines; keep when the body works after frontmatter normalization. A tie goes to drop.
- **Normalization.** Every copied skill loses `metadata.opencode/*` keys. Every `agents/openai.yaml` is reduced to the policy-only marker. No other harness-specific files ship under `agents/`.
- **Manual-only.** Skills with both hiding markers appear in the `AGENTS.md` index. A person can name a skill with `$<name>` or `/<name>` and Junior reads the file.
- **No `SKILLS.md`.** The `AGENTS.md` index and this section replace the source guide.
- **Standards.** `usr`'s coding standards are mirrored as a portable subset under `.agents/standards/`, with the CLI under `scripts/standards`. The target repository's own instructions win, so the fleet-specific stack standards are dropped and the TypeScript and GitHub Actions standards are adapted to Junior. The done gate in `AGENTS.md` runs `select --base` once per changed repository, from the repository itself or from a sibling checkout, followed by `simplify`, a stale-docs fix, and tests on the target CI's runtime.
- **CLI allowlist.** `scripts/clis.list` names every shipped executable; `scripts/check` fails on an unlisted one, and rejects `todo` even if listed. `todo` stays out because junior and junior-prod track planned work in GitHub issues, and its workspace lookup assumes a home directory the sandbox does not have. A new CLI needs the rule above and a recorded reason.
- **Tracker.** `junior` and `junior-prod` track planned work in GitHub issues. The review and triage skills file, extend, and close issues with `gh issue`; they do not create a `TODO.md` backlog. RFCs stay in a repository that already keeps them; otherwise the issue carries the options and decision.
- **No new skills.** Every shipped procedure comes from `usr`. A new skill enters only through `campaign-plan` and preflight.
- **Checker scope.** The forbidden-token rule covers the repository's instruction and maintenance surface: `AGENTS.md`, `UPSTREAM`, `docs/**`, the skills, the standards, both sync lists, `clis.list`, and workflows. The README is excluded because it must name the dropped harnesses; `scripts/check` is excluded because it contains the patterns.
- **Publishing.** Treat tracked files, history, fixtures, and GitHub posts as public. Keep credentials in the runtime's secret store. Keep private app config, internal artifacts, and transcripts in approved private storage. Review public diffs even when the index check passes.

## Checks

Run `scripts/verify` after staging changes. It uses Python 3.14, the interpreter declared in the production app, and runs the contract checker, repository tests, and mdtool CLI and embedded tests.

`scripts/standards` reads the Git state of the current directory. From a sibling checkout, run `python3.14 ../jstack/scripts/standards select --base BASE` to check the target repository's changes.

`scripts/check` prints one line per rule and `check: ok`, or `fail <rule> <file>:<line>` per failure and exits 1. The public-tree rule reads the Git index. The other rules check the working tree. Run the checker from a Git checkout. CI runs the contract checker, the checker and selector test files, and mdtool's embedded suite. The missing upstream mdtool CLI tests are adapted in `scripts/test_mdtool.py` and run by `scripts/verify`. At the pinned source revision the sync dry run should report no updates.
