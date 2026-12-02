# CI evidence collection

`scripts/ci-campaign collect` turns raw provider dumps into one normalized
evidence file per run, and `compare` judges two evidence files comparable
or not before any timing delta is trusted.

## Inputs

For each measured run, capture:

- Trigger identity: workflow, event, and the timestamp the run was created.
- Revision identities: head SHA, base SHA, and the tested merge revision
  where the provider synthesizes one.
- Scenario: the named workload (small change, full suite, master-equivalent;
  see the repository's CI reference, e.g. `references/sentry-ci.md`).
  A commit SHA alone does not freeze the workload.
- All result pages: every page of jobs, every attempt, every check run, and
  every legacy status. Each dump's `total_count` declares its expected size; pass an
  explicit expected total when the API omits it. A short collection is
  incomplete, never a zero-duration success.
- Required contexts: the branch protection's required list, each with the
  expected reporting App where more than one App can report the name.
- Environment identities: runner class and architecture, cache regime and
  key, coverage or balancer artifact identity, selected-test digest, shard
  assignments, and relevant toolchain and service versions.

Freeze external selection inputs where practical. Otherwise record the
artifact identities above and treat runs with different identities as
incomparable.

## Required gates

A gate is required only by (context, App). Collect three sources and match
all of them:

- Actions jobs, with per-step `started_at` and `completed_at`.
- Check Runs, including runs reported by Apps outside the repository's own
  Actions (for example a downstream repository's App reporting on the PR).
- Legacy commit statuses, where the provider still serves them. A status
  only satisfies an App-constrained gate when its reporting identity is
  established (for example the `github-actions[bot]` creator for a
  GitHub Actions gate); an unrelated bot's status with the same words
  leaves the required gate unobserved.

An external required check appears in Check Runs but never in the
repository's Actions runs. A collector that reads only Actions runs
declares the pipeline green while a required gate is missing, failing, or
still running.

## Resolution and identity

The collector preserves provider identities before reducing them:
repository, run, attempt, job, check suite and check run, status,
reporting integration, SHAs, timestamps, and collection source. Duplicate
pages and rows from a different revision are rejected, not deduplicated
away: a repeated page never completes a collection.

Each required gate resolves the relevant attempt first, then judges its
conclusion. A newer queued or running check supersedes an older success;
retries stay as separate attempts while duplicate API representations of
one attempt join into it. Gates sharing a context but constrained to
different Apps stay distinct.

Four facts stay separate in the evidence record:

- All required results are known (`results_known`).
- All required results are acceptable (`acceptable`).
- Every required completion time is known (`completions_known`).
- The intended work actually ran (`work_executed`; a skipped gate fails this
  even when skipping was correct).

One `complete_run` boolean cannot carry all four; the record keeps each,
and a comparison requires the first three.

## Normalization

For each required gate, record:

- State and conclusion per attempt: success, failure, skipped, canceled,
  neutral, timed out, or still running.
- Timing per attempt from provider timestamps: queue, runner waiting,
  setup, execution, and downstream completion.
- Retries as separate attempts. A retried gate that finally passes keeps
  every attempt in the record; the wall time uses the attempt the campaign
  designated before the run.

Skipped work is first-class evidence. A successful aggregate check can
legitimately mean a suite was correctly skipped; that is different from a
faster execution of the suite, and the record distinguishes them. The
constituent job and check-run listings preserve which work ran, so an
aggregate success cannot erase skipped tests.

Anything unobserved stays unknown. A missing page, a superseded attempt,
or an unobserved downstream gate never becomes a zero-duration success,
and a run with an unobserved required gate is not comparable to a fully
observed one. Legacy status timestamps count with their own semantics: a
required check that finishes after every Actions job still sets the wall.

## Wall time

The wall time is the elapsed time from the defined trigger to completion
of the last required gate. Explain it with the dependency graph and
timestamps: which gate was last, what it waited for, and where the time
went. Overlapping steps are never summed; dependent jobs are never reduced
to a bare max. Full-pipeline latency needs a known completion time for
every required final gate; otherwise latency stays unknown.

## Comparison and admission

Two evidence files are comparable only when each carries complete
required provenance (scenario, contract digest, runner class, head, and
provider repo and run identity), shares the scenario, contract, runner,
and repo, and has no unobserved gates or incomplete sources. Missing
provenance is incompatible, not merely unrecorded. One shared validation
serves `compare`, run admission, and `decide`, so the advisory command
cannot bless what the decision command rejects.

Declare a treatment explicitly when the experiment changes it: shard
layout, selection, coverage, balancer, cache, or any other workload
descriptor may differ across sides only when the attempt names it with
`--treatment` (or `compare --allow-differing`). `wall_s` is a
provider-derived metric and cannot be overridden by caller metrics; every
metric must be a finite number, and wall time must be a nonnegative
duration.

For sharding comparisons, also compare the union of executed test IDs and
the duplication policy. For selection comparisons, the evidence must also
name the independent correctness oracle and the representative
changed-file scenarios it covered.

## Screening and confirmation intervals

For repeated timing samples within one scenario, the record keeps per-side
medians and a bootstrap improvement interval over alternating samples.
Screening may use a small default sample count to find candidates. The
decision rule for accepting a candidate requires the improvement
interval's lower bound to exceed the practical improvement threshold; an
interval that merely excludes zero but sits inside the threshold is
`inconsequent`, not a win. Confirmation uses a fresh, predetermined sample
plan recorded before it runs.
