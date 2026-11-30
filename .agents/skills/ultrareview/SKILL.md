---
name: ultrareview
description: "Use for /ultrareview: a thorough review of one whole repository that refreshes its docs to match the code and files prioritized findings as issues and RFCs. A router to the other skills, not a restatement of them."
disable-model-invocation: true
---

# Ultrareview

One repository in, two deliverables out: docs that match the code, and tickets in the repository's canonical tracker (with RFCs where a design or a decision needs sign-off) for the few things most worth fixing. `junior` and `junior-prod` track planned work in GitHub issues; file, extend, and close them with `gh issue`. This skill only routes: load the skill named for each topic and use its tests and proof standard, for review only (report what they find; never run their edit steps). The docs refresh below is the one edit step. You may change only documentation, RFCs, and the repository's issues, plus comments removed per `comment-cleanup`.

## Rules

- **The scope is the repo you are in,** not its dependencies or deployment. Name what you did not cover.
- **The code is the truth.** When docs and code disagree, fix the doc. If the code is what is wrong, leave it and file a finding.
- **No smoke-test or CI findings.** A missing test is a finding only when a named behavior has no check.
- **Big picture only.** A finding must change what the owner does: a correctness, security, data, reliability, delivery, or maintainability risk, or something that slows every future change. No style, naming, formatting, or anything a linter would catch, unless the missing check is the finding. None is a valid result.
- **No finding without evidence:** a `file:line` you read or a command you ran. Never invent a caller, API, or version.
- **Follow the repo's instructions.** Read its AGENTS.md first. Run the cheapest existing check once for a baseline and say what it was.
- **Use the repository's tracker.** `junior` and `junior-prod` track planned work in GitHub issues; file, extend, and close them with `gh issue`. Do not create a `TODO.md` backlog or a competing tracker. A repository that already keeps RFCs under `docs/rfc/` may use one for a design decision; otherwise put the options and recommendation in the issue.

## Steps

1. **Orient.** Read AGENTS.md, README, manifests, CI config, the open issues, any `docs/rfc/`, and recent `git log --stat` for churn. Find entry points, boundaries, how it is tested, built, released, and run, then take the baseline.
2. **Review** through the lenses below. On a big repo, give each group of rows to a read-only Junior child agent, told which lens files to read, and ask for candidate findings in the ticket shape. Merge findings that share a root cause and rank them.
3. **Prove the top.** Before a P1 or P2 stands, prove the fact it depends on with the `blast-radius` ladder. Check any measured claim with `benchmark-checklist`. A finding you cannot prove is marked `unproven` or downgraded.
4. **Refresh the docs** (below), after the review, so dead code you found is not documented.
5. **File the findings** (below).
6. **Check.** `git diff --stat` shows only docs, comments, `docs/rfc/`, `docs/roadmap.md`, and deleted legacy campaign docs; the only ticket record outside the diff is the issues this run opened or closed, and nothing durable was lost. Every claim you kept in a doc traces to code that exists. Every finding has a priority, a recommendation, and a `Fix with`.

## Lenses

A name without a skill directory is a principle: apply it from the question in the third column.

| Aspect | Skill or principle | Ask at repo scale |
| --- | --- | --- |
| Boundaries and public API | `api-surface-and-module-boundaries` | Is the surface wider than the contract? Do dependencies run one way? |
| Domain model | `make-invalid-states-unrepresentable`, `typing-audit` | Do the core types admit states the domain forbids, and do declared types match runtime behavior? |
| Duplicated facts, config | `single-source-of-truth`, `deduplicate` | Which facts, defaults, limits, and repeated logic live in several places? |
| Effects and testability | `isolate-effects` | Is decision logic tangled with I/O, clocks, and environment? |
| Errors | `error-model` | Are failures typed, propagated, and mapped consistently, or swallowed? |
| Concurrency, lifecycle | `lifecycle-concurrency` | Leaked tasks or processes, unbounded queues, retries, shutdown? |
| Persisted state | `durable-state` | Can the schema or wire format evolve safely? Who writes concurrently? |
| Implicit state machines | `audit-implicit-state-machine` | Which lifecycles hide in flags, nullables, loose strings, or parallel collections with reachable invalid states or repeated guards? |
| Untrusted input, OS | `os-boundaries` | Paths, symlinks, temp files, platform code, `unsafe`? |
| Security | `security` | What can a hostile input or unauthorized caller do that the owner did not intend, and where do secrets, weak crypto, or disabled verification leave that reachable? |
| Tests | `test-audit` | Judge the strategy and sample the riskiest areas; do not audit every test. Judge against the suite shape `test-audit` defines. |
| Performance | `make-it-fast` | Is there removable work on the hot paths? |
| Dead weight | `dead-code-archaeology` | Dead code, finished flags, legacy paths: prove liveness. |
| Navigability | `make-code-search-a-reliable-navigation-boundary` | Does text search reach definitions, callers, tests, and docs? |
| Comments | `comment-cleanup` | Which comments excuse a workaround or claim a constraint nothing enforces? Each is a finding about that code, and the spreading ones are the worst. |
| Recurring mistakes | [`root-cause`](../root-cause/SKILL.md) | Which defect classes recur in history and have no guard? |

No skill covers these, so ask directly:

- **Build and release:** reproducible, pinned, can it ship and roll back. Read CI config only to learn this; propose no new CI.
- **Dependencies:** abandoned, duplicated, unpinned, heavy.
- **Operability:** can an operator see a failure, configure the system, and recover.

## Docs refresh

Bring the whole repo's docs up to date with the code, with one writer. Where the code is wrong rather than the doc, that becomes a finding. `docs/rfc/` is the only doc file you create, and only in a repository that already keeps RFCs; tickets are issues, not files. Comments follow `comment-cleanup` in its review mode, and its findings take the area of the code they excuse.

Check that every relative Markdown link resolves, every documented command exists, and every claim traces to code. Edit docs and comments, never behavior.

Then roll up campaigns. For each campaign section of `docs/roadmap.md` whose state says it is complete, and whose deliverables you confirm in the code, move what a future reader needs (the design rationale, invariants, constraints, and decisions still in force) into the durable docs (README, AGENTS.md, or `docs/` topic files), stated in domain terms with no campaign names or IDs. Then delete the campaign's section and **Sequence** items, update **Status**, and delete any entry it owned in a `DECISIONS.md` file, if the repository has one. A legacy `docs/CAMPAIGN-*.md` is rolled up the same way when complete, and otherwise moved into the roadmap and deleted. Do not keep logs of what was completed or per-item histories; git history is the record. Leave campaigns that are active, paused, or winding down untouched, and file a finding for a "complete" one whose deliverables are not in the code.

Delete a completed RFC the same way. An RFC is done when its accepted design is implemented and its ticket is closed.

## Findings

File each finding in the repository's canonical tracker, following the evidence and priority rules below; `junior` and `junior-prod` use GitHub issues, so create or extend one with `gh issue`. Rate by impact times likelihood, never by effort.

- **Issues already open** are re-verified, not duplicated: close one that is fixed, update one that drifted, and keep its number. A new finding takes the next number.
- **A finding that needs a design or an owner's call** gets a draft RFC under `docs/rfc/` when the repository already keeps RFCs, linked from its issue; otherwise put the options and recommendation in the issue. Choices only the owner can make belong in the RFC's Open questions or in the issue.
- **The reply carries what a ticket cannot:** scope, the baseline check, what was not covered, a 3 to 5 sentence summary naming the one or two themes behind most findings, and 2 to 4 designs or guards a future change should not erode.

**The test:** the owner can hand any finding to its `Fix with` skill tomorrow without more investigation, and a newcomer can follow the docs without meeting a stale command.

**Report:** the docs files changed or removed (including campaign docs rolled up and where their content went) and what was cut; finding counts by priority with the P1 titles and the issue numbers and RFC IDs filed; checks run and not run; open decisions.
