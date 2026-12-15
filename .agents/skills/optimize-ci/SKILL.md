---
name: optimize-ci
description: "Apply when CI is slow, a pipeline takes too long, jobs queue or time out, a change should cut continuous-integration wall time without dropping coverage, or parallel CI experiments need one coordinator and comparable evidence. Skip local build or runtime performance (use make-it-fast), one-off benchmark reviews, and CI changes that are not about time."
---

# Optimize CI

Cut the time a change waits for a green pipeline. The wall clock runs from the defined trigger to completion of the last required gate; total job minutes are the budget. Improve the first without silently multiplying the second. For parallel experiments, run a campaign: one coordinator, one record, comparable evidence; see [the campaign reference](references/campaign.md).

## Frame it

- **Pick the outcome and trigger.** Time-to-green for a PR, time-to-publish for a release, or runner minutes. Name the workflow, event, and required gates.
- **Use the provider's own timings.** Prefer per-step `started_at`/`completed_at` over log wording. On GitHub: `gh run view <run> -R <owner>/<repo>` for jobs; `gh api repos/<owner>/<repo>/actions/jobs/<id> --jq '.steps[] | [.number,.name,.started_at,.completed_at,.conclusion] | @tsv'` for steps; `gh run list --commit <sha> --json ...` for a SHA's queue and status. Queue time is `createdAt` to `started_at`, not run time.
- **Collect every gate the branch protection requires.** Actions jobs alone are not the pipeline. Pull Actions jobs, Check Runs, and legacy commit statuses together, and match each to its required context and reporting App. A required check reported by a separate App from another repository never appears in the first repository's Actions runs. See [the evidence reference](references/evidence.md).
- **Build the critical path.** Slowest required gate, its slowest step, and what that step serializes, from the dependency graph and timestamps. Never sum overlapping steps or take a bare max across dependent jobs: report elapsed time from the defined trigger to completion of the last required gate, then decompose it into prerequisite waiting, runner waiting, setup, execution, and downstream completion. Mark every component the provider does not expose as unknown. A missing page, a superseded attempt, or an unobserved downstream gate is unknown, never a zero-duration success. Speeding a non-critical job changes nothing.
- **Defer measurement rules.** Baseline, representative workload, and fair comparison come from [make-it-fast](../make-it-fast/SKILL.md); vet every number with [benchmark-checklist](../benchmark-checklist/SKILL.md).

## Pick the target in this repository

Work one repository per change. Name the workflow and event whose wall time matters, then take the critical job and its slowest steps from `gh run list`, `gh run view`, and the jobs API. If the work covers several repositories, handle them one at a time; do not rank across a fleet or depend on a separate checkout.

Leave a repository another session is already optimizing, unless that session is a worker in your campaign and the coordinator assigned you disjoint owned paths; see [the campaign reference](references/campaign.md).

## Find the removable work

- **Serial loops over independent passes.** Negative controls, matrix rows, per-toolchain or per-profile runs, per-OS smoke suites. Time each pass; a step named `make oracle controls` can hide seven passes, six of them sequential.
- **Cold setup repeated per job.** Image builds that never write their cache, dependency fetches, tool downloads, empty target directories. Check the cache direction: `cache-from` without `cache-to` never fills.
- **A mounted fresh workspace.** The job recompiles the world; cache the toolchain or target keyed by lockfile and toolchain file, or reuse the image.
- **Tests that wait.** Production timeouts, retries, sleeps. [test-audit](../test-audit/SKILL.md) owns the repair; never delete a test to win time.
- **Queueing and fan-out.** Shared concurrency groups, too many tiny jobs whose setup dominates, runner classes that queue.

## Apply the repository's test standards

These cut time and flakiness together; apply them in the repository's own test commands, not only in CI:
- **Python:** Run pytest through the repository's existing parallel runner and keep its network guard on. Replace real network calls with recorded or hand-written response fixtures. A test that truly needs the network states why and is treated as debt; do not run the suite serially in CI to dodge the guard.
- **No unintended network in test jobs:** prohibit network dependencies the repository did not intend, while preserving the repository's intentional service network and isolation contract (databases, services, and fixtures its suites explicitly prepare). Where the runner allows it, sandbox the test command after fetching dependencies in a separate step. A test that fails only without network is a fixture gap unless the suite's contract names that service.
- **Keep the repository's tools:** do not speed a job by replacing a tool, image, or toolchain the repository already uses with an upstream build. If the existing producer is slow, fix it where it lives.

## Change the shape, keep the contract

- **Parallelize before deleting coverage.** Bound to the runner's CPUs; pass the granted CPU set into containers on Linux (`--cpuset-cpus`). Expect sublinear speedup on CPU-bound passes: four passes on a four-vCPU runner bought about 2.3x, not 4x. Use the measured ratio to decide whether more runners (a matrix) are worth the extra minutes.
- **Make shared setup concurrency-safe first.** A fetch helper that writes one `*.part` path races; prefetch once serially, then fan out. Same for shared caches, ports, and fixture paths.
- **Choose in-job parallelism or a matrix by setup cost.** In-job keeps one build and one runner; a matrix buys wall time with repeated setup and more runner minutes. Prefer in-job when setup is expensive, a matrix when isolation and per-control visibility matter. When one step dominates the job, shard that step into its own jobs so it runs beside the test and e2e work; the critical path becomes the longer of the two. Give a shared cache one writer and let the shards read it. Moving a step out can also lose the warm build it left for a later step, so compare the whole job.
- **Check what each shard rebuilds.** A shard that repeats the shared step it waited for gains nothing behind that step; start it at once instead. New cache keys start cold: each new job pays its full setup on the first run, and a restored cache can hide a fresh-runner bug (for example, a root-owned build directory), so measure a warm rerun and read the cold run's failures. For sharding experiments, compare the union of executed test IDs and the duplication policy, not only totals.
- **Keep failure semantics.** A parallel wrapper must exit nonzero when any child fails; prove it with a stubbed failing child, not by inspection. Ensure a skipped or absent step cannot look green.
- **Preserve required checks and coverage.** Use [test-pyramid](../test-pyramid/SKILL.md) for tier boundaries and manual-only work; use [test-audit](../test-audit/SKILL.md) to judge whether a suite earns its cost. Dropping coverage or a required check is an owner decision, not an optimization. For selection experiments, prove the oracle against representative changed-file scenarios; fewer tests is not evidence of better selection.
- **Re-measure; the limiter moves.** After each change, re-rank the steps.

## Verify in the real pipeline

- Run the smallest real workflow path that exercises the change, then read the new step and job durations from the provider. A local microbenchmark cannot show queue behavior, cache reuse, or matrix wall time. Never wrap `gh run watch` and report the wrapper's elapsed time as CI latency: use provider timestamps and explicit run identities as the reported measurements.
- Name the scenario and compare only within it: same trigger, same commit class, same runner class, same selection policy. A short selected run is not comparable to a full run, and a PR run on one architecture is not comparable to a master run on another. Record which tests ran and why; freeze external selection inputs where practical, otherwise record their identities and decline to treat drifted runs as interchangeable. See [the evidence reference](references/evidence.md) and, for Sentry, [the Sentry CI reference](references/sentry-ci.md).
- Report queue, runner waiting, setup, execution, and downstream completion separately, plus runner minutes. Keep run attempts separate and preserve executed, skipped, failed, canceled, and retried work as first-class evidence.
- Confirm a failing child fails the job and that the new path still runs every required check, including checks reported outside Actions.

## GitHub specifics

- **Timing.** The jobs API is the source of per-step truth; `gh run view --job <id> --log` needs `-R <owner>/<repo>` outside the repo.
- **Dispatch gating.** A release workflow may require green CI for the exact SHA (a `require-green-ci.sh` step). Wait for every non-release run on that SHA to complete before dispatching; a merge after that check moves the SHA and aborts the dispatch.
- **Timing.** The jobs API is the source of per-step truth; `gh run view --job <id> --log` needs `-R <owner>/<repo>` outside the repo.
- **Dispatch gating.** A release workflow may require green CI for the exact SHA (a `require-green-ci` step). Wait for every non-release run on that SHA to complete before dispatching; a merge after that check moves the SHA and aborts the dispatch.
- **Prove the cache entry exists.** `gh api repos/OWNER/REPO/actions/caches --jq '.actions_caches[]|[.key,.size_in_bytes]'` must list the new key at a plausible size after the first green run; a restore step taking about a second means it restored nothing. Common silent failures:
  - **Save needs a green job.** `actions/cache` saves only when the job succeeds, so a cold run that fails, even in an unrelated final step, never fills the cache.
  - **Files written inside a container.** Files the container writes as another user, or with mode `0600`, make the post-job `tar` fail with "Permission denied", and nothing is saved. Hand the cache directories back with `sudo chown -R "$(id -u):$(id -g)"` after the container exits.
  - **The cache capacity limit.** Buildx `cache-to: type=gha,mode=max` stores every intermediate layer and can fill the repository's cache capacity, after which least-recently-used eviction removes the compile cache. Read the repository's actual cache policy and current usage with `gh api repos/OWNER/REPO/actions/cache/usage`; never hardcode the default limit. Use `mode=min` when the image build is cheap.
- **Cache scopes.** Docker/buildx `cache-from` only reads. Add `cache-to: type=gha,scope=<key>` with the same scope to populate it, using `mode=max` only when intermediate layers are expensive and the capacity allows it.
- **Concurrency.** Groups cancel superseded runs; check the key does not serialize unrelated jobs.
- **Which workflow runs.** A `pull_request` run uses the workflow from the PR branch (same-repo), so the new shape is exercised there; `push` on the default branch uses the merged version.
- **Disabled-on-PR suites.** A job turned off on PRs (`vars.X != 'off'`) but required at release time moves its failure to the release. Budget it deliberately; never call a release green on PR-only evidence.
- **Campaign runs.** One coordinator owns the record; workers return result manifests and patches or immutable branch commits, never shared mutable state. Use `scripts/ci-campaign` for the record, evidence collection (`fetch` reads a run's GitHub receipts, `collect --receipts` normalizes them), stale-proposal guard, and resume. Screening selects candidates on screening evidence; only a preregistered confirmation on fresh evidence advances the accepted revision. Keep experimental PRs draft until selected, one writer per branch, no pushes to a branch while its measurement is in flight, and restack or retarget only through the coordinator. See [the campaign reference](references/campaign.md).

**The test:** the slowest required gate shrinks, every required check still runs and can fail the job, and the report shows queue, setup, execution, downstream, and wall time plus runner minutes before and after.

**Report:** trigger, scenario, and jobs measured; run, attempt, and artifact identities; critical path and limiter; the change; before/after queue/runner-wait/setup/execution/downstream/wall and runner minutes; failure-path proof; which external inputs were frozen or recorded; what stayed unmeasured or unknown; and any coverage or cost decision left to the owner.

**PR description:** an optimization PR's description must state before → after timings, because they are the reason for the change. Give the slowest required check and the wall time to the last required gate as `before → after` medians, with the change in seconds and percent, the attempt count per side, and the baseline and candidate run IDs. Add runner minutes when they move. This overrides any default that keeps CI results out of PR descriptions. Leave the full report in the reply.
