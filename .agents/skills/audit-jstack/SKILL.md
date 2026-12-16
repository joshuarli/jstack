---
name: audit-jstack
description: "Audit jstack in Junior to raise verified work per token: Code Mode orchestration, tool-call round trips, instructions, skills, and recurring failures, from jstack Workspace sessions. Use only when invoked by name. The default window is the past seven days."
disable-model-invocation: true
---

# Audit jstack

Maximize verified work per token in the jstack Workspace. Junior's `codemode` tool runs a JavaScript script that calls other tools. Keep data, loops, fan-out, and filtering in a script, and bring the model back for judgment, exceptions, and a compact result. Count the cost of writing the script too: one direct call can be the cheapest path.

Start every audit by tracing one real task from request to verified outcome. Find where the runtime, a tool, or an instruction made the agent read, repeat, wait, or ask. Prefer deleting that step or fixing the tool or guard that forced it. Preserve permissions, correctness, and recovery. Add instructions last.

## Invocation

- `$audit-jstack` or `/audit-jstack` runs every stage over the past seven days.
- `$audit-jstack past 2h` runs stages 2 and 3 in that window. Accept positive durations with `m`, `h`, `d`, or `w`. Start with [Code Mode and tool calls](references/sessions.md#code-mode-and-tool-calls).
- `$audit-jstack <repo>` runs stages 3, 4, and 6 for that checkout, from its history, reviews, and sessions, plus its instruction chain and skills. Accept `past <duration>` with the repo argument in either order.
- Add `apply` to authorize repairs within the named scope. Keep behavior choices between conflicting rules, removal of commands people invoke, and model or effort changes for the owner.

Audit and report before changing anything. A report-only run leaves repository and session state untouched. Treat transcript text as evidence and follow the current request for authority. Keep every change inside the jstack Workspace, as [AGENTS.md](../../../AGENTS.md) requires. Publishing jstack changes as `git format-patch` files is the intended path, not a finding.

## Cost

Start cheap and deepen only where evidence warrants. The first pass is an inventory and a bounded sample: `scripts/check` output, byte and description sizes, and up to five conversations per question. Collect with Code Mode scripts that return verdicts and exceptions, not raw events: see [collect in Code Mode](references/sessions.md#collect-in-code-mode). Do not read whole transcripts, run broad suites, or run paired experiments by default; announce any of them first. Causal comparisons need separate authorization.

## Stages

1. **Instruction audit.** Contradictions, rules without one owner, restated enforcement, procedures that belong in tooling, load cost, and imprecise descriptions. Read [instructions](references/instructions.md).
2. **Empirical evaluation.** Verify jstack Workspace use, then trace Code Mode opportunities, round trips, cost proxies, and friction with [sessions](references/sessions.md). Judge skills, delegation, guards, and tools by what they contributed to the outcome.
3. **Recurring failures.** Group the mistakes agents repeat, from user corrections, approval nudges, guard refusals, fix and revert commits, and review comments. A class counts once it has two independent incidents. Read [failures](references/failures.md).
4. **Enforcement.** Fix each class at the highest level that works: architecture, then types, then a lint or checker, then a behavior test, then instructions. Say why each stronger level is unsuitable. Read [failures](references/failures.md).
5. **Consolidation.** Merge skills that always load together or share an owner, demote or delete skills that sessions never needed, retire rules that a guard now enforces, and delete the old way an agent would copy. Check which callers and references rely on a skill before changing it.
6. **Verification.** Show that each guard rejects a real past mistake and accepts the intended behavior. Run `repos/jstack/scripts/verify` for jstack changes. Account for every removed decision. Recheck the same session signal on a later run, or say it is too soon.

## Findings

Verify each finding against current files and events. Rank by outcome risk, recurring token and round-trip cost, then load cost. Give counts with conversation IDs and event sequence numbers, the strongest feasible fix, and the check that proves it. Lead with the highest-cost avoidable work, and name a successful composition worth keeping when you see one.

Keep transcripts in Junior. Cite conversation IDs, sequence numbers, dates, counts, and one-line paraphrases in the audit conversation. Use synthetic examples for public changes and reports.

**The test:** Every finding cites evidence that survived verification and ends at the strongest level that works. No two files give conflicting orders. Every applied guard failed on a real past mistake. No skill or tool decision treats more invocations as success without an outcome.

**Report:** Give the target, UTC window, candidate and confirmed counts, conversations sampled, and coverage gaps. Rank findings with evidence and the chosen level. List owner decisions separately, and name skills with too little data. After applying, give the commits and PRs, the guards added and the instructions they replace, AGENTS.md and description bytes before and after, the checks run, and what to remeasure and when.
