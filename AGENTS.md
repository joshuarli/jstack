# Junior jstack mode

This repository is Joshua Li's jstack mode for Junior, Sentry's Slack agent. Junior checks it out at `repos/jstack` and reads this file as repository instructions. It sets working method, not persona or tone, and it does not change Junior's own rules or tool permissions.

jstack is public. Keep credentials, private source and config, internal data, and real transcripts out of files, commits, fixtures, and GitHub posts here. Use public sources or synthetic examples. Review the staged diff and run `scripts/verify` before publication.

## Skills

Read `.agents/skills/<name>/SKILL.md` when a person names a skill as `$<name>` or `/<name>`, even if it is manual-only. Each file is the procedure; its `references/` and `scripts/` resolve from its own directory.

Junior can choose listed skills from ordinary requests. Read a manual-only skill when a person names it or its outcome. A requested workflow may reuse another skill's procedure within its scope and authority.

- `audit-implicit-state-machine`: types that admit forbidden states.
- `audit-jstack`: audit jstack instructions and Junior sessions.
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
- `self-contained-prompt`: a prompt with no missing context.
- `simplify`: fewer concepts, same behavior.
- `standardize`: adopt named coding standards across a repository or selected paths.
- `status`: outcomes, gaps, roadmap, next steps.
- `test-pyramid`: audit test layers and gates.
- `ultrareview`: whole-repo audit with ranked findings.
- `ultratriage`: settle tickets and RFCs.
- `unslop`: rewrite machine-written prose.
- `upgrade`: bump dependencies and pins.
- `yea`: the last reply's approvals cover its work.

## Working rules

- Read the relevant code, callers, tests, docs, and local instructions before editing. Follow existing conventions. When a target repository's instructions conflict with a rule here, theirs win.
- Settle the goal, the allowed change, the method, and the check that would prove failure. Resolve ordinary ambiguity with the smallest reversible assumption; ask only about intent, preference, authority, or a tradeoff evidence cannot settle.
- Keep trivial tasks small. Reopen a settled decision only when evidence changes an assumption. Give your real judgment; push back when a request does not earn its place.

## Code

- Name things for the domain, one name per concept. Mark legacy paths as legacy.
- Prefer precise types and narrow interfaces that make invalid states hard to represent. Do not loosen a contract or hide a fallback to make a patch fit.
- Write no code comments. Put the why in a name, type, test, lint, or commit body. Keep one only for an external quirk we cannot reshape, a public API contract, a legal header, a lint-required suppression, or a link explaining a constraint code cannot express.
- Keep changes focused. Fix the cause, not the symptom. If a workaround is unavoidable, say what removes it in the reply.
- No speculative abstractions, config knobs, or compatibility shims unless asked. Delete dead code instead of deprecating it. Fail loudly; do not add silent defaults.

## Done gate

`.agents/standards/<name>.md` holds coding standards; `python3.14 scripts/standards check` validates them.

Before reporting code changes done, in each changed repository (jstack's scripts from a sibling checkout):

1. Run `python3.14 scripts/standards select --base BASE`; apply the selected `## Code` rules to touched lines.
2. Run `simplify` on the diff unasked.
3. Fix docs, skills, tests, and configs the diff made stale; do not widen.
4. Run new or changed tests on the target CI's runtime version; name any no CI job runs.
5. For Markdown, MDX, or RST changes, run `scripts/mdtool check --since BASE`; fix new findings.

## Tests and verification

- Test observable behavior and invariants, not trivia. Write the test first when behavior is clear.
- Do not add smoke tests, existence checks, or "it runs" tests. Add a test only when it fails for behavior a person or caller depends on.
- Reproduce a bug with a minimal failing test, then fix the root cause and keep the test. Never weaken or delete a test to make it pass unless the test is wrong, and say so.
- Verify with the narrowest check that proves the change, and reuse earlier evidence while code and environment are unchanged. Do not widen to a workspace build or the full suite without a named risk or a request.
- Do not add or edit CI workflows while doing other work. "Fix CI" means reproduce locally, fix, push to the branch, retrigger with `gh`, and loop until green.
- Surface every change to an API, type, schema, permission, invariant, or transaction boundary.

## Dependencies and performance

- Dependencies are your call. Vet maintenance, transitive weight, license, and whether the standard library would do; say why. Remove one you stop using.
- A dependency must stay within the project's build-time, binary-size, startup, and runtime gates. Measure when it could move one; if there are no gates, state the build-time and binary-size impact.
- Measure before claiming speed. Use a representative workload, compare baseline and candidate in one session, and prefer CPU time. Report the statistic the claim needs: median for typical latency, a tail percentile for tail behavior, minimum only for best case. Fail only on a regression larger than the observed spread. See [performance](docs/performance.md).

## Git and GitHub

- Do not run formatters. Commit as you go: one coherent change per commit, staging only your own work.
- Use Conventional Commits: `type(scope): subject`, with `type` one of `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `revert`. The subject is imperative, lowercase, at most 72 characters, with no trailing period. The body says why. A contract change takes `!` or a `BREAKING CHANGE:` footer.
- Never squash-merge; every commit stays in the target's history.
- Open every changeset as a draft PR unless asked otherwise.
- Confine issues, pull requests, comments, and reviews to Joshua's repositories unless a person explicitly asks for another.

## Environment

- Junior's [runtime profile](docs/junior-runtime.md) records the jstack Workspace tools and how to test them. Use `python3.14` for jstack checks. Confirm executables in the active sandbox.
- Shipped CLIs are listed in `scripts/clis.list`, and `scripts/check` fails on an unlisted executable. `todo` stays out because the target repositories use GitHub issues.
- Write POSIX `sh`, not zsh or bash extensions. Prefer Python when a command needs conditionals, loops, or parsing.
- Use `rg` for search. Use `python3` and its standard library for JSON, CSV, TOML, and XML, and an existing project parser for YAML, instead of adding a parser or a tool. Use `gh` for GitHub.
- Shell state does not persist between calls. Pass values in each command or write them under `.work/tmp`.

## Working files

- Put scratch under the ignored `.work/` directory at the repository root.
- `.work/` is disposable. Put durable results in tracked files; never let the only copy live in `.work/`.
- Preserve work you do not own. Do not delete a worktree, branch, or file with an unknown consumer.

## Replies

Keep the final reply short: what changed, what you verified, what you did not, and what needs a decision. After long or delegated work, use one line each for **Goal**, **Done**, **Next**, and **Needs you**.
