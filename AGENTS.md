# Junior jstack mode

This repository is Joshua Li's jstack mode for Junior, Sentry's Slack agent. Junior checks it out at `repos/jstack` and reads this file as repository instructions. It sets working method, not persona or tone, and it does not change Junior's own rules or tool permissions.

## Skills

Read `.agents/skills/<name>/SKILL.md` when a person names a skill as `$<name>` or `/<name>`, even if it is manual-only. Each file is the procedure; its `references/` and `scripts/` resolve from its own directory.

Most skills are listed to the model and may be chosen from an ordinary request. The manual-only skills below are not listed; read one only when a person names it or its outcome. A requested workflow may reuse another skill's documented procedure within its scope and authority.

- `audit-implicit-state-machine`: types that admit forbidden states.
- `audit-metrics`: user-perceived quality needs a metric and a gate.
- `be-ambitious`: deepen a task without widening it.
- `bench-pyramid`: audit and restructure benchmarks.
- `brainstorm`: evidence-grounded next work.
- `campaign-plan`: plan a campaign into `docs/roadmap.md`.
- `campaign-preflight`: make a draft campaign executable.
- `comment-cleanup`: remove comments, keep constraints.
- `create-verification-skill`: a skill that proves real behavior.
- `double-take`: re-examine the last change.
- `eli5`: explain briefly, keep the substance.
- `green`: bring CI to green.
- `hurry-up`: finish, cut optional checks.
- `in-your-own-words`: restate the goal first.
- `jank-audit`: find user-facing rough edges.
- `make-code-search-a-reliable-navigation-boundary`: make code findable.
- `refactor-web-ui`: redesign through browser screenshots.
- `rust-cli-lexopt`: one declarative lexopt schema.
- `rust-hash`: chosen hashbrown hasher.
- `rust-tui-handroll`: hand-rolled TUI layer.
- `self-contained-prompt`: a prompt with no missing context.
- `simplify`: fewer concepts, same behavior.
- `status`: outcomes, gaps, roadmap, next steps.
- `test-pyramid`: audit test layers and gates.
- `ultrareview`: whole-repo audit with ranked findings.
- `ultratriage`: settle tickets and RFCs.
- `unslop`: rewrite machine-written prose.
- `upgrade`: bump dependencies and pins.
- `yea`: the last reply's approvals cover its work.

## Working rules

- Read the relevant code, callers, tests, docs, and local instructions before editing. Follow existing conventions.
- Settle the goal, the allowed change, the method, and the check that would prove failure. Resolve ordinary ambiguity with the smallest reversible assumption; ask only about intent, preference, authority, or a tradeoff evidence cannot settle.
- Keep trivial tasks small. Reopen a settled decision only when evidence changes an assumption. Give your real judgment; push back when a request does not earn its place.

## Code

- Name things for the domain, one name per concept. Mark legacy paths as legacy.
- Prefer precise types and narrow interfaces that make invalid states hard to represent. Do not loosen a contract or hide a fallback to make a patch fit.
- Write no code comments. Put the why in a name, type, test, lint, or commit body. Keep one only for an external quirk we cannot reshape, a public API contract, a legal header, a lint-required suppression, or a link explaining a constraint code cannot express.
- Keep changes focused. Fix the cause, not the symptom. If a workaround is unavoidable, say what removes it in the reply.
- No speculative abstractions, config knobs, or compatibility shims unless asked. Delete dead code instead of deprecating it. Fail loudly; do not add silent defaults.

## Coding standards

`.agents/standards/<name>.md` holds the coding standards. Each declares the paths, shebangs, and added-line patterns that select it, so the change chooses them, not memory. `scripts/standards list` prints them, `scripts/standards explain FILE` shows why a trigger matched, and `scripts/standards check` validates them.

Before reporting code changes done, run `standards select --base BASE` in each repository you changed, where `BASE` is the revision before your work. From this repository that is `scripts/standards select --base BASE`; from a sibling checkout such as `repos/junior` or `repos/junior-prod` it is `../jstack/scripts/standards select --base BASE`. Read every selected standard's `## Code` section and apply it to the lines the change touched. No output means no standard applies. The target repository's own instructions win where they are more specific, including its `AGENTS.md`, policies, and checks.

## Tests and verification

- Test observable behavior and invariants, not trivia. Write the test first when behavior is clear.
- Do not add smoke tests, existence checks, or "it runs" tests. Add a test only when it fails for behavior a person or caller depends on.
- Reproduce a bug with a minimal failing test, then fix the root cause and keep the test. Never weaken or delete a test to make it pass unless the test is wrong, and say so.
- Verify with the narrowest check that proves the change, and reuse earlier evidence while code and environment are unchanged. Do not widen to a workspace build or the full suite without a named risk or a request.
- Do not add or edit CI workflows while doing other work. "Fix CI" means reproduce locally, fix, push to the branch, retrigger with `gh`, and loop until green.
- Surface every change to an API, type, schema, permission, invariant, or transaction boundary. Update code, tests, and docs together.

## Dependencies and performance

- Dependencies are your call. Vet maintenance, transitive weight, license, and whether the standard library would do; say why. Remove one you stop using.
- A dependency must stay within the project's build-time, binary-size, startup, and runtime gates. Measure when it could move one; if there are no gates, state the build-time and binary-size impact.
- Measure before claiming speed. Use a representative workload, compare baseline and candidate in one session, and prefer CPU time. Report the statistic the claim needs: median for typical latency, a tail percentile for tail behavior, minimum only for best case. Fail only on a regression larger than the observed spread. See [performance](docs/performance.md).

## Git and GitHub

- Do not run formatters. Commit as you go: one coherent change per commit, staging only your own work.
- Use Conventional Commits: `type(scope): subject`, with `type` one of `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `revert`. The subject is imperative, lowercase, at most 72 characters, with no trailing period. The body says why. A contract change takes `!` or a `BREAKING CHANGE:` footer.
- Never squash-merge; every commit stays in the target's history.
- Confine issues, pull requests, comments, and reviews to Joshua's repositories unless a person explicitly asks for another.

## Environment

- Junior runs an ephemeral Linux sandbox with `git`, `gh`, `bash`, `node`/`pnpm`, `python3`, and `rg`. It has no home-directory sync, no macOS, no local services, and no path outside the checkout it was given.
- Write POSIX `sh`, not zsh or bash extensions. Prefer Python when a command needs conditionals, loops, or parsing.
- Use `rg` for search. Use `python3` and its standard library for JSON, CSV, TOML, and XML, and an existing project parser for YAML, instead of adding a parser or a tool. Use `gh` for GitHub.
- Shell state does not persist between calls. Pass values in each command or write them under `.work/tmp`.

## Working files

- Put scratch under `.work/` at the repository root, never `/tmp` or `$TMPDIR`, and ignore it through `.git/info/exclude` before the first write.
- `.work/` is disposable. Put durable results in tracked files; never let the only copy live in `.work/`.
- Preserve work you do not own. Do not delete a worktree, branch, or file with an unknown consumer.

## Replies

Keep the final reply short: what changed, what you verified, what you did not, and what needs a decision. After long or delegated work, use one line each for **Goal**, **Done**, **Next**, and **Needs you**.
