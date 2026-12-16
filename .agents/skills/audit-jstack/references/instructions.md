# Instruction audit

Read this for stage 1 and for applying instruction fixes. Run commands from the Workspace root.

## Scope and cost

- Audit everything Junior loads in a jstack session: the jstack [AGENTS.md](../../../../AGENTS.md), the listed descriptions of jstack skills, the `AGENTS.md` files and repository skill lists of the other Workspace checkouts, and the skill bodies and references that conflicts or session evidence implicate. For `$audit-jstack <repo>`, the scope is that repository's instruction chain and local skills.
- Weight findings by load cost. `AGENTS.md` files and listed descriptions load on every model call; skill bodies load only on use. `python3.14 repos/jstack/scripts/check` measures the jstack budget only. Count the other checkouts' bytes separately with `wc -c`.

## Audit (read-only)

1. **Inventory.** Run the checker. Rank files in scope by bytes, and listed skills by description length.
2. **Review in this order.** Give each finding as `file:line`, the quoted text, a replacement or "delete", and a one-line reason.
   - Contradictions between files, including Junior's system rules and the other checkouts' `AGENTS.md`, quoted on both sides.
   - Rules without one owner: the same rule in several files, or overlapping skills that should merge or point.
   - Procedures that belong in tooling: a fixed sequence of commands that an agent repeats by hand. Propose a standard-library script with tests, and leave the skill only the judgment.
   - Restated enforcement: prose that repeats a checker, plugin guard, or runtime refusal. Cut it to the judgment the guard leaves open.
   - Bloat, and facts pinned to a version that will go stale.
   - Placement: material needed at one step belongs in `references/`, linked at that step.
   - Unclear wording: more than one reading, jargon, or stacked qualifiers.
   - Invocation precision: a listed description names the tasks that need its body and stays silent for adjacent requests. Manual-only skills stay manual.
   - Skills missing **The test:** or **Report:**.

## Apply

- Preserve every decision. Per file, compare backticked tokens with ``git show HEAD:<file> | rg -o '`[^`]+`' | sort -u``, and name each removed token as moved or dropped.
- Commit one logical change at a time, and run `scripts/verify` after staging.
- Expect modest savings from prose alone. Larger cuts come from guards and consolidation.
