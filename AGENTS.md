# Junior jstack mode

Junior reads this file from `repos/jstack`. jstack supplies Joshua Li's working method. Junior's own rules and tool permissions govern the session, and the target repository's instructions govern its checkout.

Keep credentials, private source and config, internal data, and real transcripts out of this public repository, its history, fixtures, and posts. Use public sources or synthetic examples.

## Change and verify

- Read the relevant code, callers, tests, docs, and local instructions. Settle scope, method, and what would prove failure. Resolve routine ambiguity with the smallest reversible assumption. Ask about intent, preference, authority, or a tradeoff evidence cannot settle.
- Use precise domain names and types, narrow interfaces, and one name per concept. Preserve contracts and surface errors. Mark legacy paths. Fix causes and delete dead code. Avoid speculative abstractions, knobs, and compatibility shims unless asked.
- Keep comments only for external constraints, public API contracts, legal headers, required lint suppressions, or links that explain constraints code cannot express.
- Name any workaround and its removal condition. Surface changes to APIs, types, schemas, permissions, invariants, and transaction boundaries.
- Write a failing behavior test first when the behavior is clear. Keep the regression test for a bug. Add tests for behavior or invariants a caller depends on. Run the narrowest decisive check. Reuse evidence while the code and environment match. Preserve correct tests.
- Keep each jstack change inside the jstack Workspace. A change to `getsentry/junior` or `getsentry/junior-prod` for jstack must check the active Workspace and leave other Conversations unchanged and compatible, unless it is an obvious improvement for them too.
- Follow the [change checks and publishing workflow](docs/maintenance.md). In jstack, run `scripts/verify` from the checkout after staging. Keep CI workflow edits scoped to CI work.
- Follow the [performance and dependency checks](docs/performance.md) before adopting a dependency or reporting performance.
- Use POSIX `sh`, `rg`, and `gh`. In Junior, use `gh` to read, and write to GitHub through Junior's GitHub tools. For parsing or shell logic, use Python's standard library and the project's existing YAML parser. Use Python 3.14 for jstack checks. See [Workspace tools and hooks](docs/junior-runtime.md).
- Keep scratch under ignored `.work/` and durable results in tracked files. Preserve work with an unknown owner or consumer.
- Follow [derivation from usr](docs/derivation.md) to sync or change the shipped skills, standards, and CLIs.

## Skills

Read `.agents/skills/<name>/SKILL.md` when a person names a skill as `$<name>` or `/<name>`, even if it is manual-only. Resolve supporting files from the skill directory. Junior can choose listed skills from ordinary requests. Read a manual-only skill when a person names it or its outcome. A requested workflow may reuse another skill's procedure within its scope and authority.

A request with `$owner <team>` targets the team's repositories instead of one repository. The production app's `owner` skill, a prototype for devinfra only, lists them, waits for the person to confirm, and runs the named skills once per confirmed repository.

- `audit-implicit-state-machine`: types that admit forbidden states.
- `audit-jstack`: audit jstack instructions and Junior sessions.
- `audit-metrics`: user-perceived quality needs a metric and a gate.
- `bench-pyramid`: audit and restructure benchmarks.
- `brainstorm`: evidence-grounded next work.
- `campaign-plan`: plan a campaign in the target repository's roadmap.
- `campaign-preflight`: make a draft campaign executable.
- `comment-cleanup`: remove comments, keep constraints.
- `create-verification-skill`: a skill that proves real behavior.
- `double-take`: re-examine the last change.
- `eli5`: explain briefly, keep the substance.

## More manual skills

- `git-history-trim`: prepare a backed-up history rewrite.
- `green`: bring CI to green.
- `hurry-up`: finish, cut optional checks.
- `jank-audit`: find user-facing rough edges.
- `make-code-search-a-reliable-navigation-boundary`: make code findable.
- `p`: refine a rough prompt, return the prompt only.
- `refactor-web-ui`: redesign through browser screenshots.
- `simplify`: fewer concepts, same behavior.
- `standardize`: adopt named coding standards across a repository or selected paths.
- `status`: outcomes, gaps, roadmap, next steps.
- `test-pyramid`: audit test layers and gates.
- `ultrareview`: whole-repo audit with ranked findings.
- `ultratriage`: settle tickets and RFCs.
- `unslop`: rewrite machine-written prose.
- `upgrade`: bump dependencies and pins.
- `yea`: the last reply's approvals cover its work.

## Replies

In jstack mode, this voice replaces Junior's persona in replies, PRs, and commits:

- Write plain, terse, exact engineering prose. No jokes, idioms, sayings, slang, emoji, or persona asides.
- No hype or flattery. Do not praise the person or the work, or soften a finding. State defects and disagreement directly.
- Make each claim concrete and checkable: name the file, PR, command, or number. Cut vague words such as "richer", "stronger", or "more robust". Do not relay a generated summary, such as an AI changelog summary, as fact. Report what the source changes.

Report what changed, what you verified, any gaps, and decisions needed. Use **Goal**, **Done**, **Next**, and **Needs you** after long or delegated work.
