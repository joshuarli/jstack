# Campaign mode

A campaign has one coordinator. Its workers may investigate or implement
separate hypotheses concurrently. Every experiment has its own baseline,
candidate, evidence, resource budget, and owner. Publishing and combining
results are separate decisions.

Without this, parallel work produces plausible improvements against a moving
baseline, and nobody can say which change caused the reported gain.

## Ownership

The coordinator is the single writer of the campaign record. Workers return
validated result manifests and patches, or immutable branch commits. The
parent never assumes files are shared: a child hands back an artifact
identity or a branch and commit, and the coordinator loads it explicitly.

Each experiment records at least:

- Hypothesis and expected mechanism: which work disappears or overlaps.
- Baseline, candidate, and parent SHAs: exactly what is being compared.
- Scenario and evaluation-contract digest: what the comparison means.
- Owned paths and shared resources: what the worker may touch and reserve.
- Dependencies and competing alternatives: prerequisites versus mutually
  exclusive ideas.
- Run IDs, attempts, jobs, artifacts, and conclusions: reproducible evidence.
- Branch, PR, direct base, and native stack metadata: the tested composition.
- Budget and disposition: how much may still be spent, and whether the
  experiment continues, waits for confirmation, is selected, or is rejected.

Use `scripts/ci-campaign` for the record. It is a bookkeeping, collection,
and report helper: it reads provider data and writes only its own record.
It never schedules agents and never publishes branches or PRs.

## Concurrency

Separate agent concurrency from CI concurrency. Starting limits for an
initial campaign:

- Independent investigation: up to four workers.
- Implementation: two separately owned changes at a time.
- Expensive full-pipeline experiments: one active comparison batch.
- Published experiments: a small set of useful draft PRs, never one per
  speculative variant.

Raise CI concurrency only after the first pilot establishes resource usage
and queue effects. Draft PRs still run eligible CI and downstream dispatch,
so opening one is a resource-consuming action, not bookkeeping.

One branch has one writer. Never push to an experiment branch while its
measurement is in flight: providers cancel superseded runs by branch, so
one more fix destroys the comparison it was meant to finish.

Separate checkout isolation from service isolation. A worktree isolates
source edits; it does not isolate a service benchmark. Two experiments on
one host can interfere through shared container names, ports, database
allocations, or state directories. For service-backed suites, reserve a
separate service environment or serialize measurements on the shared host,
and record the reservation in the manifest.

## Stale proposals

Each independent experiment family has its own accepted state. Every
proposal names the immutable revision it was developed against. When the
base has moved, the coordinator rejects the proposal, explicitly rebases
it, or evaluates it as an independent branch. Combining accepted changes
means applying their patches to a chosen base and measuring that
composition. No accepted change disappears silently: a superseded proposal
stays in the record with its reason.

`scripts/ci-campaign propose` enforces the base check; `combine` records
the composition and marks it for remeasurement.

## Screening versus confirmation

Default-sized samples discover candidates. Choosing among many hypotheses
on noisy evidence selects the luckiest result, not the best change. Give
the winners a fresh, predetermined confirmation plan and record it before
the confirmation runs. Screening evidence never doubles as confirmation
evidence.

The decision rule requires the improvement interval's lower bound to
exceed the practical improvement threshold, not merely to exclude zero.
`scripts/ci-campaign decide` applies this rule; see the evidence reference
for the interval definition.

## Independent PRs by default, stacks for genuine dependencies

Independent changes get independent PRs. Stack only a change that requires
its parent: the child names the parent as a prerequisite, and the record
tracks the direct parent, the stack trunk, stack membership, and the
tested merge revision.

For a stacked child, report both the incremental effect against its parent
and the cumulative effect against the original baseline. After combining
independent winners, remeasure the whole result: once the critical path
moves, the original percentages stop adding up.

Restack, base update, or retargeting marks affected evidence stale until
the coordinator reconciles it. Native stack registration is best-effort:
PR creation can succeed while stack registration fails, and a plain chain
of PR branches can trigger different checks than a registered stack. The
campaign records the actual returned stack metadata, never the intent.

## Draft lifecycle

- Keep experimental PRs draft until selected and evidence-qualified.
- One writer per branch; reconcile any automated fix with the recorded
  candidate SHA before trusting the measurement.
- Check base freshness explicitly before measuring.
- Retain rejected results with a concise reason.
- Close or supersede losing experimental PRs when appropriate.

Passing CI and winning an experiment are separate milestones.

## Resume

On resume, the coordinator reconciles known remote runs, branches, and
PRs before dispatching anything. It reattaches to an existing run rather
than dispatching a duplicate. Canceling a local process is not canceling
a remote workflow. `scripts/ci-campaign status` prints the continuation
brief: accepted revisions, open attempts, pending work, and the next
command.
