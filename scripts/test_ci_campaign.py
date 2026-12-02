#!/usr/bin/env python3
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from typing import override


type TestJson = dict[str, TestJson] | list[TestJson] | str | int | float | bool | None
type TestObject = dict[str, TestJson]

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts/ci-campaign"
FIXTURES = ROOT / "scripts/fixtures/ci-campaign"
WORK = ROOT / ".work/tmp"

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40
REPO = "example/repo"

SENTRY_HEAD = "4326f15b05ed36cc5ca0ec9522cc63bee5a9d151"
JSTACK_HEAD = "179ca0c8a8fe5e263891d44b574c422854cae693"


def run_cli(workdir: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def iso_moment(base: datetime, seconds: float) -> str:
    return (base + timedelta(seconds=seconds)).isoformat(timespec="seconds").replace("+00:00", "Z")


def navigate(value: TestJson, *keys: str) -> TestJson:
    current = value
    for key in keys:
        if not isinstance(current, dict):
            raise AssertionError("expected object at " + key)
        current = current[key]
    return current


def navigate_list(value: TestJson, *keys: str) -> list[TestJson]:
    found = navigate(value, *keys)
    if not isinstance(found, list):
        raise AssertionError("expected array at " + keys[-1])
    return found


def as_test_object(value: TestJson, what: str) -> TestObject:
    if not isinstance(value, dict):
        raise AssertionError("expected object for " + what)
    return value


def field_str(value: TestJson, *keys: str) -> str:
    found = navigate(value, *keys)
    assert isinstance(found, str)
    return found


def field_float(value: TestJson, *keys: str) -> float:
    found = navigate(value, *keys)
    assert isinstance(found, (int, float)) and not isinstance(found, bool)
    return float(found)


def write_evidence(path: Path, wall: float, head: str = SHA_A, run_id: str = "run-1",
                   scenario: str = "backend-selected", complete: bool = True,
                   contract: str = "contract-1", runner: str = "ubuntu-24.04-arm") -> None:
    path.write_text(
        json.dumps(
            {
                "schema": 2,
                "scenario": scenario,
                "contract_digest": contract,
                "trigger": "2026-12-02T00:43:11Z",
                "head": head,
                "base": SHA_B,
                "merge_revision": None,
                "runner_class": runner,
                "cache": "cache-1",
                "coverage": "cov-1",
                "balancer": "bal-1",
                "selection": "sel-1",
                "shards": "3",
                "provider": {"repo": REPO, "run_id": run_id, "run_attempt": 1},
                "sources_complete": {"jobs": True, "checks": True, "statuses": True},
                "gates": {},
                "constituents": {"jobs": [], "skipped_jobs": [], "check_runs": []},
                "unobserved": [],
                "failed": [],
                "skipped": [],
                "wall_s": wall if complete else None,
                "critical_gate": "Backend" if complete else None,
                "components": {
                    "queue_s": None,
                    "runner_wait_s": None,
                    "setup_s": None,
                    "execution_s": None,
                    "downstream_s": None,
                },
                "component_notes": [],
                "metrics": {"wall_s": wall} if complete else {},
                "complete_run": complete,
                "readiness": {
                    "results_known": complete,
                    "acceptable": complete,
                    "completions_known": complete,
                    "work_executed": complete,
                },
                "collected_at": "2026-12-02T01:00:00Z",
            }
        )
        + "\n"
    )


def write_provider(tmp: Path, prefix: str, head: str, trigger: str, wall: float, gates: tuple[str, ...] = ("Backend",), run_id: str = "1", repo: str = REPO) -> dict[str, Path]:
    base = datetime.fromisoformat(trigger.replace("Z", "+00:00"))
    checks = {
        "total_count": len(gates),
        "check_runs": [
            {
                "id": 1000 + index,
                "name": gate,
                "head_sha": head,
                "status": "completed",
                "conclusion": "success",
                "started_at": iso_moment(base, 10),
                "completed_at": iso_moment(base, wall),
                "app": {"slug": "github-actions"},
            }
            for index, gate in enumerate(gates)
        ],
    }
    paths = {
        "jobs": tmp / (prefix + "-jobs.json"),
        "checks": tmp / (prefix + "-checks.json"),
        "statuses": tmp / (prefix + "-statuses.json"),
        "required": tmp / (prefix + "-required.json"),
    }
    paths["jobs"].write_text(json.dumps({"total_count": 0, "jobs": []}))
    paths["checks"].write_text(json.dumps(checks))
    paths["statuses"].write_text("[]")
    paths["required"].write_text(json.dumps([{"context": gate, "app": "github-actions"} for gate in gates]))
    return paths


class CampaignTest(unittest.TestCase):
    @override
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-test-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.record = self.tmp / "campaign.json"

    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return run_cli(self.tmp, *args)

    def load_record(self) -> TestObject:
        return as_test_object(json.loads(self.record.read_text()), "campaign record")

    def init_campaign(self) -> None:
        result = self.cli(
            "init", "--record", str(self.record), "--campaign", "ci", "--objective", "cut wall time"
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def add_experiment(self, name: str = "setup", baseline: str = SHA_A) -> None:
        result = self.cli(
            "add-experiment",
            "--record", str(self.record),
            "--id", name,
            "--hypothesis", "cache the toolchain",
            "--mechanism", "skip the rebuild",
            "--scenario", "backend-selected",
            "--baseline", baseline,
            "--contract-digest", "contract-1",
            "--owner", "coordinator",
            "--budget-runs", "12",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def record_side(self, experiment: str, attempt: int, side: str, walls: list[float], start: int = 0, head_base: str = SHA_A, head_cand: str = SHA_B) -> None:
        head = head_base if side == "baseline" else head_cand
        for index, wall in enumerate(walls):
            label = "%s-%d" % (side, start + index)
            path = self.tmp / ("evidence-%s.json" % label)
            write_evidence(path, wall, head=head, run_id=label)
            result = self.cli(
                "record-run",
                "--record", str(self.record),
                "--experiment", experiment,
                "--attempt", str(attempt),
                "--run-id", label,
                "--side", side,
                "--evidence", str(path),
            )
            self.assertEqual(result.returncode, 0, result.stderr)


class CollectTest(unittest.TestCase):
    @override
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-collect-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def sentry_collect(self, out: Path, required: Path | None = None, jobs: tuple[str, ...] = ("page1", "page2"), repo: str = "getsentry/sentry", run_id: str = "46781258758", head: str = SENTRY_HEAD, extra: tuple[str, ...] = ()) -> subprocess.CompletedProcess[str]:
        files = {
            "page1": FIXTURES / "sentry-backend-jobs-page1.json",
            "page2": FIXTURES / "sentry-backend-jobs-page2.json",
            "full": FIXTURES / "sentry-backend-jobs.json",
        }
        args = ["--jobs", str(files[jobs[0]])]
        for page in jobs[1:]:
            args += ["--jobs", str(files[page])]
        required = required or (FIXTURES / "sentry-required.json")
        return run_cli(
            self.tmp,
            "collect",
            *args,
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(required),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", repo,
            "--run-id", run_id,
            "--head", head,
            "--out", str(out),
            *extra,
        )

    def test_sentry_backend_run_collects_all_required_gates(self) -> None:
        out = self.tmp / "evidence.json"
        required = self.tmp / "required.json"
        entries = json.loads((FIXTURES / "sentry-required.json").read_text())
        entries.append({"context": "backend migration tests", "app": "github-actions"})
        required.write_text(json.dumps(entries))
        result = self.sentry_collect(out, required=required)
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(evidence["unobserved"], [])
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "success")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "state"), "success")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "via"), "check-runs")
        self.assertIn("backend migration tests", navigate_list(evidence, "skipped"))
        self.assertEqual(navigate(evidence, "provider"), {
            "repo": "getsentry/sentry", "run_id": "46781258758", "run_attempt": None})
        constituents = as_test_object(navigate(evidence, "constituents"), "constituents")
        self.assertIn("backend migration tests", navigate_list(constituents, "skipped_jobs"))
        self.assertTrue(any(navigate(job, "name") == "Backend" for job in navigate_list(constituents, "jobs")))
        fixture = as_test_object(json.loads((FIXTURES / "sentry-backend-jobs.json").read_text()), "fixture jobs")
        fixture_jobs = navigate_list(fixture, "jobs")

        def moment(value: str) -> datetime:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))

        summed = sum(
            (moment(field_str(job, "completed_at")) - moment(field_str(job, "started_at"))).total_seconds()
            for job in fixture_jobs
        )
        self.assertLess(field_float(evidence, "wall_s"), summed)
        critical_name = field_str(evidence, "critical_gate")
        critical = as_test_object(navigate(evidence, "gates", critical_name), "critical gate")
        self.assertEqual(
            navigate(evidence, "wall_s"),
            (moment(field_str(critical, "completed_at")) - moment("2026-12-02T00:43:11Z")).total_seconds(),
        )
        self.assertEqual(
            navigate(evidence, "sources_complete"), {"jobs": True, "checks": True, "statuses": True}
        )
        self.assertEqual(navigate(evidence, "readiness"), {
            "results_known": True, "acceptable": True,
            "completions_known": True, "work_executed": False,
        })

    def test_missing_page_is_incomplete_not_zero(self) -> None:
        out = self.tmp / "evidence.json"
        fixture = FIXTURES / "sentry-backend-jobs-page1.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(fixture),
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "getsentry/sentry",
            "--run-id", "46781258758",
            "--head", SENTRY_HEAD,
            "--total-jobs", "16",
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "sources_complete", "jobs"), False)
        self.assertFalse(evidence["complete_run"])

    def test_duplicate_page_is_rejected(self) -> None:
        out = self.tmp / "evidence.json"
        fixture = FIXTURES / "sentry-backend-jobs-page1.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(fixture), "--jobs", str(fixture),
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "getsentry/sentry",
            "--run-id", "46781258758",
            "--head", SENTRY_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("duplicate", result.stderr)

    def test_mixed_revision_rows_are_rejected(self) -> None:
        out = self.tmp / "evidence.json"
        result = self.sentry_collect(out, head=JSTACK_HEAD)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("dumps identify", result.stderr)

    def test_collect_requires_provider_identity(self) -> None:
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--head", SENTRY_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 2, result.stdout)

    def test_retries_stay_separate_attempts(self) -> None:
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "retry-jobs.json"),
            "--checks", str(FIXTURES / "retry-checks.json"),
            "--statuses", str(FIXTURES / "retry-statuses.json"),
            "--required", str(FIXTURES / "retry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "example/repo",
            "--run-id", "retry-1",
            "--head", SHA_A,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        gate = as_test_object(navigate(evidence, "gates", "Backend"), "Backend gate")
        self.assertEqual(navigate(gate, "state"), "success")
        self.assertEqual(navigate(gate, "attempts"), 2)

    def test_missing_external_gate_is_unobserved(self) -> None:
        checks = as_test_object(json.loads((FIXTURES / "sentry-check-runs.json").read_text()), "checks fixture")
        kept: list[TestJson] = []
        for item in navigate_list(checks, "check_runs"):
            if navigate(item, "name") != "getsentry / backend":
                kept.append(item)
        checks["check_runs"] = kept
        checks["total_count"] = len(kept)
        partial = self.tmp / "checks-partial.json"
        partial.write_text(json.dumps(checks))
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(partial),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "getsentry/sentry",
            "--run-id", "46781258758",
            "--head", SENTRY_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "state"), "unobserved")
        self.assertIn("getsentry / backend", navigate_list(evidence, "unobserved"))
        self.assertIsNone(evidence["wall_s"])
        self.assertFalse(evidence["complete_run"])

    def test_spoofed_status_cannot_satisfy_external_gate(self) -> None:
        checks = {"total_count": 0, "check_runs": []}
        partial = self.tmp / "checks-empty.json"
        partial.write_text(json.dumps(checks))
        statuses = [{
            "context": "getsentry / backend", "state": "success",
            "target_url": "https://example.invalid/1",
            "creator": {"login": "vercel[bot]"},
            "created_at": "2026-12-02T00:44:00Z", "updated_at": "2026-12-02T00:45:00Z",
        }]
        status_file = self.tmp / "statuses-spoof.json"
        status_file.write_text(json.dumps(statuses))
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(partial),
            "--statuses", str(status_file),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "getsentry/sentry",
            "--run-id", "46781258758",
            "--head", SENTRY_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "state"), "unobserved")
        self.assertFalse(evidence["complete_run"])

    def test_running_check_supersedes_older_success(self) -> None:
        checks = {
            "total_count": 2,
            "check_runs": [
                {
                    "id": 1, "name": "Backend", "head_sha": SHA_A, "status": "completed",
                    "conclusion": "success", "started_at": "2026-12-02T00:43:20Z",
                    "completed_at": "2026-12-02T00:44:20Z", "app": {"slug": "github-actions"},
                },
                {
                    "id": 2, "name": "Backend", "head_sha": SHA_A, "status": "in_progress",
                    "conclusion": None, "started_at": "2026-12-02T00:46:00Z",
                    "completed_at": None, "app": {"slug": "github-actions"},
                },
            ],
        }
        checks_file = self.tmp / "checks-running.json"
        checks_file.write_text(json.dumps(checks))
        required = self.tmp / "required.json"
        required.write_text(json.dumps([{"context": "Backend", "app": "github-actions"}]))
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--checks", str(checks_file),
            "--statuses", str(FIXTURES / "retry-statuses.json"),
            "--required", str(required),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "example/repo",
            "--run-id", "run-9",
            "--head", SHA_A,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "running")
        self.assertFalse(evidence["complete_run"])
        self.assertIsNone(evidence["wall_s"])

    def test_late_status_sets_wall_time(self) -> None:
        jobs = {
            "total_count": 1,
            "jobs": [{
                "id": 7, "name": "Backend", "status": "completed", "conclusion": "success",
                "started_at": "2026-12-02T00:43:20Z", "completed_at": "2026-12-02T00:44:20Z",
                "created_at": "2026-12-02T00:43:11Z", "run_attempt": 1, "head_sha": SHA_A,
                "labels": ["x"], "steps": [],
            }],
        }
        jobs_file = self.tmp / "jobs-one.json"
        jobs_file.write_text(json.dumps(jobs))
        checks = {"total_count": 1, "check_runs": [{
            "id": 8, "name": "external gate", "head_sha": SHA_A, "status": "completed",
            "conclusion": "success", "started_at": "2026-12-02T00:43:20Z",
            "completed_at": "2026-12-02T00:44:20Z", "app": {"slug": "github-actions"},
        }]}
        checks_file = self.tmp / "checks-one.json"
        checks_file.write_text(json.dumps(checks))
        statuses = [{
            "context": "slow downstream", "state": "success",
            "target_url": "https://example.invalid/2",
            "creator": {"login": "github-actions[bot]"},
            "created_at": "2026-12-02T00:44:00Z", "updated_at": "2026-12-02T00:53:11Z",
        }]
        status_file = self.tmp / "statuses-late.json"
        status_file.write_text(json.dumps(statuses))
        required = self.tmp / "required.json"
        required.write_text(json.dumps([
            {"context": "Backend", "app": "github-actions"},
            {"context": "slow downstream", "app": "github-actions"},
        ]))
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(jobs_file),
            "--checks", str(checks_file),
            "--statuses", str(status_file),
            "--required", str(required),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "example/repo",
            "--run-id", "run-10",
            "--head", SHA_A,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(evidence["wall_s"], 600.0)
        self.assertEqual(evidence["critical_gate"], "slow downstream")

    def test_same_context_different_apps_stay_distinct(self) -> None:
        checks = {
            "total_count": 2,
            "check_runs": [
                {
                    "id": 11, "name": "Backend", "head_sha": SHA_A, "status": "completed",
                    "conclusion": "success", "started_at": "2026-12-02T00:43:20Z",
                    "completed_at": "2026-12-02T00:44:20Z", "app": {"slug": "github-actions"},
                },
                {
                    "id": 12, "name": "Backend", "head_sha": SHA_A, "status": "completed",
                    "conclusion": "failure", "started_at": "2026-12-02T00:43:25Z",
                    "completed_at": "2026-12-02T00:45:20Z", "app": {"slug": "external-ci"},
                },
            ],
        }
        checks_file = self.tmp / "checks-apps.json"
        checks_file.write_text(json.dumps(checks))
        required = self.tmp / "required.json"
        required.write_text(json.dumps([
            {"context": "Backend", "app": "github-actions"},
            {"context": "Backend", "app": "external-ci"},
        ]))
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--checks", str(checks_file),
            "--statuses", str(FIXTURES / "retry-statuses.json"),
            "--required", str(required),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", "example/repo",
            "--run-id", "run-11",
            "--head", SHA_A,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "Backend [github-actions]", "state"), "success")
        self.assertEqual(navigate(evidence, "gates", "Backend [external-ci]", "state"), "failure")
        self.assertFalse(evidence["complete_run"])

    def test_reserved_metric_override_is_rejected(self) -> None:
        out = self.tmp / "evidence.json"
        metrics = self.tmp / "metrics.json"
        metrics.write_text(json.dumps({"wall_s": 1}))
        result = self.sentry_collect(out, extra=("--metrics", str(metrics)))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("wall_s", result.stderr)

    def test_jstack_minimal_run_collects(self) -> None:
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "jstack-check-jobs.json"),
            "--checks", str(FIXTURES / "jstack-check-runs.json"),
            "--statuses", str(FIXTURES / "jstack-statuses.json"),
            "--required", str(FIXTURES / "jstack-required.json"),
            "--trigger", "2026-12-01T23:42:04Z",
            "--scenario", "release-gate",
            "--repo", "joshuarli/jstack",
            "--run-id", "46772246417",
            "--head", JSTACK_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(navigate(evidence, "gates", "check", "state"), "success")
        self.assertIsNotNone(evidence["wall_s"])


class CompareTest(unittest.TestCase):
    @override
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-compare-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.baseline = self.tmp / "baseline.json"
        self.candidate = self.tmp / "candidate.json"
        write_evidence(self.baseline, 600.0, head=SHA_A, run_id="base-1")
        write_evidence(self.candidate, 540.0, head=SHA_B, run_id="cand-1")

    def test_identical_shape_compares(self) -> None:
        result = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate)
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = as_test_object(json.loads(result.stdout), "decision report")
        self.assertTrue(navigate(report, "comparable"))
        self.assertEqual(navigate(report, "delta_s"), -60.0)

    def test_different_runner_class_is_incompatible(self) -> None:
        candidate = as_test_object(json.loads(self.candidate.read_text()), "candidate evidence")
        candidate["runner_class"] = "ubuntu-24.04-x64"
        self.candidate.write_text(json.dumps(candidate))
        out = self.tmp / "report.json"
        result = run_cli(
            self.tmp,
            "compare",
            "--baseline", str(self.baseline),
            "--candidate", str(self.candidate),
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        report = as_test_object(json.loads(out.read_text()), "comparison report")
        self.assertFalse(navigate(report, "comparable"))
        self.assertIn("runner_class", navigate_list(report, "differing"))
        self.assertNotIn("delta_s", report)

    def test_different_contract_is_incompatible(self) -> None:
        candidate = as_test_object(json.loads(self.candidate.read_text()), "candidate evidence")
        candidate["contract_digest"] = "contract-2"
        self.candidate.write_text(json.dumps(candidate))
        result = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate)
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("contract_digest", navigate_list(json.loads(result.stdout), "differing"))

    def test_bare_numbers_are_not_comparable(self) -> None:
        baseline = self.tmp / "bare-base.json"
        candidate = self.tmp / "bare-cand.json"
        baseline.write_text(json.dumps({"wall_s": 100}))
        candidate.write_text(json.dumps({"wall_s": 70}))
        out = self.tmp / "report.json"
        result = run_cli(
            self.tmp, "compare",
            "--baseline", str(baseline), "--candidate", str(candidate), "--out", str(out),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        report = as_test_object(json.loads(out.read_text()), "comparison report")
        self.assertFalse(navigate(report, "comparable"))
        self.assertTrue(any(isinstance(item, str) and "schema 2" in item for item in navigate_list(report, "incomplete")))

    def test_incomplete_evidence_is_incompatible(self) -> None:
        write_evidence(self.candidate, 540.0, head=SHA_B, run_id="cand-1", complete=False)
        result = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate)
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("incomplete", json.loads(result.stdout))

    def test_declared_treatment_compares(self) -> None:
        candidate = as_test_object(json.loads(self.candidate.read_text()), "candidate evidence")
        candidate["shards"] = "7"
        self.candidate.write_text(json.dumps(candidate))
        plain = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate)
        )
        self.assertEqual(plain.returncode, 1, plain.stdout)
        self.assertIn("shards", navigate_list(json.loads(plain.stdout), "differing"))
        allowed = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate),
            "--allow-differing", "shards",
        )
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertTrue(navigate(json.loads(allowed.stdout), "comparable"))


class DecideTest(CampaignTest):
    def decide(self, attempt: str = "1", plan: str = "screening") -> subprocess.CompletedProcess[str]:
        return self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup",
            "--attempt", attempt, "--plan", plan,
        )

    def test_screening_win_selects_without_advancing(self) -> None:
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        self.record_side("setup", 1, "candidate", [90.0, 90.0, 90.0])
        result = self.decide()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(navigate(json.loads(result.stdout), "result"), "better")
        record = self.load_record()
        entry = as_test_object(navigate(record, "experiments", "setup"), "setup experiment")
        self.assertEqual(navigate(entry, "accepted", "revision"), SHA_A)
        self.assertEqual(navigate(as_test_object(navigate_list(entry, "attempts")[0], "attempt"), "status"), "selected")

    def test_confirmation_flow_accepts(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        self.record_side("setup", 1, "candidate", [90.0, 90.0, 90.0])
        self.assertEqual(navigate(json.loads(self.decide().stdout), "result"), "better")
        result = self.cli(
            "register-confirmation", "--record", str(self.record),
            "--experiment", "setup", "--attempt", "1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [101.0, 99.0, 100.0], start=3)
        self.record_side("setup", 1, "candidate", [91.0, 89.0, 90.0], start=3)
        result = self.decide(plan="confirmation")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(navigate(json.loads(result.stdout), "result"), "better")
        record = self.load_record()
        entry = as_test_object(navigate(record, "experiments", "setup"), "setup experiment")
        self.assertEqual(navigate(entry, "accepted", "revision"), SHA_B)
        self.assertEqual(navigate(as_test_object(navigate_list(entry, "attempts")[0], "attempt"), "status"), "accepted")

    def test_confirmation_rejects_predating_runs(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        self.record_side("setup", 1, "candidate", [90.0, 90.0, 90.0])
        self.decide()
        self.cli(
            "register-confirmation", "--record", str(self.record),
            "--experiment", "setup", "--attempt", "1",
        )
        result = self.decide(plan="confirmation")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("fresh observations", str(navigate_list(json.loads(result.stdout), "problems")[0]))

    def test_idempotent_repeat_returns_stored_decision(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        self.record_side("setup", 1, "candidate", [90.0, 90.0, 90.0])
        self.decide()
        self.cli(
            "register-confirmation", "--record", str(self.record),
            "--experiment", "setup", "--attempt", "1",
        )
        self.record_side("setup", 1, "baseline", [101.0, 99.0, 100.0], start=3)
        self.record_side("setup", 1, "candidate", [91.0, 89.0, 90.0], start=3)
        first = self.decide(plan="confirmation")
        self.assertEqual(navigate(json.loads(first.stdout), "result"), "better")
        second = self.decide(plan="confirmation")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(navigate(json.loads(second.stdout), "result"), "better")
        record = self.load_record()
        self.assertEqual(navigate(record, "experiments", "setup", "accepted", "revision"), SHA_B)

    def test_finalized_evidence_is_immutable(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        self.record_side("setup", 1, "candidate", [90.0, 90.0, 90.0])
        self.decide()
        self.cli(
            "register-confirmation", "--record", str(self.record),
            "--experiment", "setup", "--attempt", "1",
        )
        self.record_side("setup", 1, "baseline", [101.0, 99.0, 100.0], start=3)
        self.record_side("setup", 1, "candidate", [91.0, 89.0, 90.0], start=3)
        self.decide(plan="confirmation")
        extra = self.tmp / "evidence-sneaky.json"
        write_evidence(extra, 300.0, head=SHA_B, run_id="sneaky-0")
        refused = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "sneaky-0", "--side", "candidate",
            "--evidence", str(extra),
        )
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("finalized", refused.stderr)
        record = self.load_record()
        self.assertEqual(navigate(as_test_object(navigate_list(navigate(record, "experiments", "setup"), "attempts")[0], "attempt"), "status"), "accepted")

    def test_candidate_evidence_cannot_certify_another_revision(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        wrong = self.tmp / "evidence-wrong.json"
        write_evidence(wrong, 70.0, head=SHA_A, run_id="cand-0")
        result = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "cand-0", "--side", "candidate",
            "--evidence", str(wrong),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("cannot certify", result.stdout)

    def test_replayed_evidence_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        path = self.tmp / "evidence-base-0.json"
        write_evidence(path, 100.0, head=SHA_A, run_id="provider-9")
        first = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        replay = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-1", "--side", "baseline",
            "--evidence", str(path),
        )
        self.assertEqual(replay.returncode, 1, replay.stdout)
        self.assertIn("duplicate", replay.stdout)

    def test_missing_provenance_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        path = self.tmp / "evidence-noproof.json"
        write_evidence(path, 100.0, head=SHA_A, run_id="base-0")
        evidence = json.loads(path.read_text())
        del evidence["provider"]
        path.write_text(json.dumps(evidence))
        result = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("provider", result.stdout)

    def test_interval_inside_threshold_is_not_a_win(self) -> None:
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0, 102.0, 98.0])
        self.record_side("setup", 1, "candidate", [94.0, 94.0, 94.0, 78.0, 110.0])
        result = self.decide()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = as_test_object(json.loads(result.stdout), "decision report")
        self.assertEqual(navigate(report, "result"), "inconclusive")
        detail = as_test_object(navigate(report, "detail"), "decision detail")
        self.assertGreaterEqual(field_float(detail, "improvement"), field_float(detail, "threshold"))
        first = navigate_list(detail, "improvement_interval")[0]
        assert isinstance(first, (int, float))
        self.assertLess(float(first), field_float(detail, "threshold"))
        record = self.load_record()
        self.assertEqual(navigate(record, "experiments", "setup", "accepted", "revision"), SHA_A)

    def test_kind_typo_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--kind", "wall-time",
        )
        self.assertEqual(result.returncode, 2, result.stdout)


def make_git_repo(root: Path) -> tuple[str, str, str]:
    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, timeout=60, check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()
    root.mkdir(parents=True, exist_ok=True)
    git("init", "-q")
    git("config", "user.email", "test@example.invalid")
    git("config", "user.name", "Test")
    (root / "vals.txt").write_text("100 100\n")
    git("add", ".")
    git("commit", "-qm", "A")
    revision_a = git("rev-parse", "HEAD")
    (root / "vals.txt").write_text("50 100\n")
    git("commit", "-qam", "B")
    revision_b = git("rev-parse", "HEAD")
    git("checkout", "-q", revision_a)
    (root / "vals.txt").write_text("100 1\n")
    git("commit", "-qam", "C")
    revision_c = git("rev-parse", "HEAD")
    return revision_a, revision_b, revision_c


class StaleProposalTest(CampaignTest):
    def accept_b(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.record_side("setup", 1, "baseline", [200.0, 200.0, 200.0])
        self.record_side("setup", 1, "candidate", [150.0, 150.0, 150.0])
        self.assertEqual(navigate(json.loads(self.decide_attempt(plan="screening").stdout), "result"), "better")
        self.cli(
            "register-confirmation", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1",
        )
        self.record_side("setup", 1, "baseline", [201.0, 199.0, 200.0], start=3)
        self.record_side("setup", 1, "candidate", [151.0, 149.0, 150.0], start=3)
        result = self.decide_attempt(plan="confirmation")
        self.assertEqual(navigate(json.loads(result.stdout), "result"), "better")
        record = self.load_record()
        self.assertEqual(navigate(record, "experiments", "setup", "accepted", "revision"), SHA_B)

    def decide_attempt(self, attempt: str = "1", plan: str = "screening") -> subprocess.CompletedProcess[str]:
        return self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup",
            "--attempt", attempt, "--plan", plan,
        )

    def test_stale_but_edited_proposal_is_rejected_and_retained(self) -> None:
        self.accept_b()
        stale = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_C, "--base-rev", SHA_A, "--hypothesis", "improve y",
        )
        self.assertEqual(stale.returncode, 1, stale.stdout)
        self.assertIn("stale proposal", stale.stderr)
        record = self.load_record()
        entry = as_test_object(navigate(record, "experiments", "setup"), "setup experiment")
        self.assertEqual(navigate(entry, "accepted", "revision"), SHA_B)
        rejected = as_test_object(navigate_list(entry, "attempts")[-1], "rejected attempt")
        self.assertEqual(navigate(rejected, "status"), "rejected-stale")
        self.assertEqual(navigate(rejected, "candidate_revision"), SHA_C)
        self.assertEqual(navigate(rejected, "base_revision"), SHA_A)

    def test_rebase_flag_is_removed(self) -> None:
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_C, "--base-rev", SHA_A, "--rebase",
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("rebase", result.stderr)

    def test_branch_evaluates_stale_work_as_independent_family(self) -> None:
        self.accept_b()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_C, "--base-rev", SHA_A, "--as-branch", "setup-y",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.load_record()
        branched = as_test_object(navigate(record, "experiments", "setup-y"), "branched experiment")
        self.assertEqual(navigate(branched, "accepted", "revision"), SHA_A)
        self.assertEqual(navigate(record, "experiments", "setup", "accepted", "revision"), SHA_B)

    def accept_git_candidate(self, repo: Path, candidate: str, base: str) -> None:
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", candidate, "--base-rev", base,
            "--repo", str(repo),
        )
        self.record_side("setup", 1, "baseline", [200.0, 200.0, 200.0],
                         head_base=base, head_cand=candidate)
        self.record_side("setup", 1, "candidate", [150.0, 150.0, 150.0],
                         head_base=base, head_cand=candidate)
        self.assertEqual(navigate(json.loads(self.decide_attempt(plan="screening").stdout), "result"), "better")
        self.cli(
            "register-confirmation", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1",
        )
        self.record_side("setup", 1, "baseline", [201.0, 199.0, 200.0], start=3,
                         head_base=base, head_cand=candidate)
        self.record_side("setup", 1, "candidate", [151.0, 149.0, 150.0], start=3,
                         head_base=base, head_cand=candidate)
        result = self.decide_attempt(plan="confirmation")
        self.assertEqual(navigate(json.loads(result.stdout), "result"), "better")

    def test_git_lineage_accepts_then_rejects_stale_branch(self) -> None:
        repo = self.tmp / "lineage-repo"
        revision_a, revision_b, revision_c = make_git_repo(repo)
        self.init_campaign()
        self.add_experiment(name="setup", baseline=revision_a)
        self.accept_git_candidate(repo, revision_b, revision_a)
        record = self.load_record()
        self.assertEqual(navigate(record, "experiments", "setup", "accepted", "revision"), revision_b)
        stale = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", revision_c, "--base-rev", revision_a,
            "--repo", str(repo),
        )
        self.assertEqual(stale.returncode, 1, stale.stdout)
        self.assertIn("is not the accepted revision", stale.stderr)
        record = self.load_record()
        self.assertEqual(navigate(record, "experiments", "setup", "accepted", "revision"), revision_b)
        rejected = as_test_object(navigate_list(record, "experiments", "setup", "attempts")[-1], "rejected attempt")
        self.assertEqual(navigate(rejected, "candidate_revision"), revision_c)

    def test_git_lineage_rejects_unrelated_candidate(self) -> None:
        repo = self.tmp / "lineage-repo"
        revision_a, revision_b, revision_c = make_git_repo(repo)
        self.init_campaign()
        self.add_experiment(name="setup", baseline=revision_b)
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", revision_c, "--base-rev", revision_b,
            "--repo", str(repo),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("not a descendant", result.stderr)
        record = self.load_record()
        rejected = as_test_object(navigate_list(record, "experiments", "setup", "attempts")[-1], "rejected attempt")
        self.assertEqual(navigate(rejected, "status"), "rejected-stale")


class RecordRunTest(CampaignTest):
    def test_reattach_does_not_duplicate(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        path = self.tmp / "evidence-base-0.json"
        write_evidence(path, 100.0, head=SHA_A, run_id="base-0")
        first = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path),
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("reattached", second.stdout)
        record = self.load_record()
        entry = as_test_object(navigate(record, "experiments", "setup"), "setup experiment")
        first = as_test_object(navigate_list(entry, "attempts")[0], "attempt")
        self.assertEqual(len(navigate_list(first, "runs")), 1)
        self.assertEqual(navigate(entry, "budget", "spent_runs"), 1)

    def test_side_change_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        path = self.tmp / "evidence.json"
        write_evidence(path, 100.0, head=SHA_A, run_id="base-0")
        self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path),
        )
        switched = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "candidate",
            "--evidence", str(path),
        )
        self.assertEqual(switched.returncode, 1, switched.stdout)
        self.assertIn("side change", switched.stdout)

    def test_frozen_branch_accepts_evidence_but_rejects_head_change(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.cli(
            "set-branch", "--record", str(self.record), "--experiment", "setup",
            "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B, "--frozen", "true",
        )
        path = self.tmp / "evidence.json"
        write_evidence(path, 100.0, head=SHA_A, run_id="base-0")
        recorded = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path), "--branch", "exp/setup",
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        moved = self.cli(
            "set-branch", "--record", str(self.record), "--experiment", "setup",
            "--name", "exp/setup", "--base", SHA_A, "--head", SHA_C, "--frozen", "true",
        )
        self.assertEqual(moved.returncode, 1, moved.stderr)
        self.assertIn("frozen", moved.stderr)
        record = self.load_record()
        branch = as_test_object(navigate(record, "experiments", "setup", "branches", "exp/setup"), "branch")
        self.assertEqual(navigate(branch, "head"), SHA_B)
        self.assertTrue(navigate(branch, "frozen"))

    def test_branch_move_with_open_attempt_refuses(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.cli(
            "set-branch", "--record", str(self.record), "--experiment", "setup",
            "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B, "--frozen", "false",
        )
        path = self.tmp / "evidence.json"
        write_evidence(path, 100.0, head=SHA_A, run_id="base-0")
        self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path), "--branch", "exp/setup",
        )
        moved = self.cli(
            "set-branch", "--record", str(self.record), "--experiment", "setup",
            "--name", "exp/setup", "--base", SHA_A, "--head", SHA_C, "--frozen", "false",
        )
        self.assertEqual(moved.returncode, 1, moved.stderr)
        self.assertIn("open", moved.stderr)

    def test_combine_lifecycle(self) -> None:
        self.init_campaign()
        self.add_experiment(name="setup", baseline=SHA_A)
        self.add_experiment(name="frontend", baseline=SHA_A)
        combined = self.cli(
            "combine", "--record", str(self.record), "--experiment", "setup",
            "--from-experiment", "setup", "--from-experiment", "frontend",
            "--base", SHA_A, "--candidate-rev", SHA_C,
        )
        self.assertEqual(combined.returncode, 0, combined.stderr)
        record = self.load_record()
        self.assertEqual(len(navigate_list(record, "combinations")), 1)
        combination = as_test_object(navigate_list(record, "combinations")[0], "combination")
        self.assertTrue(navigate(combination, "needs_remeasure"))
        self.assertEqual(navigate(combination, "candidate_revision"), SHA_C)
        self.assertEqual(navigate(record, "experiments", "setup", "disposition"), "confirm")
        resolved = self.cli(
            "resolve-combination", "--record", str(self.record), "--index", "0",
            "--verdict", "rejected", "--reason", "composition did not reproduce",
        )
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        record = self.load_record()
        resolved = as_test_object(navigate_list(record, "combinations")[0], "combination")
        self.assertEqual(navigate(resolved, "status"), "rejected")

    def test_combine_selected_requires_unchanged_sources(self) -> None:
        self.init_campaign()
        self.add_experiment(name="setup", baseline=SHA_A)
        self.add_experiment(name="frontend", baseline=SHA_A)
        self.cli(
            "combine", "--record", str(self.record), "--experiment", "setup",
            "--from-experiment", "setup", "--from-experiment", "frontend",
            "--base", SHA_A, "--candidate-rev", SHA_C,
        )
        record = self.load_record()
        frontend = as_test_object(navigate(record, "experiments", "frontend"), "frontend experiment")
        as_test_object(navigate(frontend, "accepted"), "accepted revision")["revision"] = SHA_B
        self.record.write_text(json.dumps(record))
        selected = self.cli(
            "resolve-combination", "--record", str(self.record), "--index", "0",
            "--verdict", "selected",
        )
        self.assertEqual(selected.returncode, 1, selected.stderr)
        self.assertIn("re-verify", selected.stderr)

    def test_status_and_context_resume_brief(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        status = self.cli("status", "--record", str(self.record))
        self.assertEqual(status.returncode, 0, status.stderr)
        summary = as_test_object(json.loads(status.stdout), "status summary")
        open_attempts = navigate_list(summary, "experiments", "setup", "open_attempts")
        self.assertEqual([navigate(item, "attempt") for item in open_attempts], [1])
        self.assertFalse(navigate(summary, "experiments", "setup", "over_budget"))
        context = self.cli("context", "--record", str(self.record))
        self.assertEqual(context.returncode, 0, context.stderr)
        self.assertIn("reconcile remote runs", context.stdout)
        self.assertIn("attempt 1 proposed", context.stdout)

    def test_over_budget_is_flagged_not_enforced(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        record = self.load_record()
        as_test_object(navigate(record, "experiments", "setup", "budget"), "budget")["spent_runs"] = 99
        self.record.write_text(json.dumps(record))
        status = self.cli("status", "--record", str(self.record))
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertTrue(navigate(as_test_object(json.loads(status.stdout), "status summary"), "experiments", "setup", "over_budget"))


class FullCampaignTest(CampaignTest):
    def collect_side(self, prefix: str, head: str, walls: list[float], trigger: str = "2026-12-02T00:43:11Z") -> list[tuple[str, Path]]:
        paths = []
        for index, wall in enumerate(walls):
            run_id = "%s-%d" % (prefix, index)
            files = write_provider(self.tmp, run_id, head, trigger, wall, run_id=run_id)
            out = self.tmp / ("evidence-%s.json" % run_id)
            result = run_cli(
                self.tmp, "collect",
                "--jobs", str(files["jobs"]),
                "--checks", str(files["checks"]),
                "--statuses", str(files["statuses"]),
                "--required", str(files["required"]),
                "--trigger", trigger,
                "--scenario", "backend-selected",
                "--repo", REPO,
                "--run-id", run_id,
                "--head", head,
                "--contract-digest", "contract-1",
                "--runner-class", "ubuntu-24.04-arm",
                "--out", str(out),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            paths.append((run_id, out))
        return paths

    def test_full_screening_to_confirmation_campaign(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        for run_id, path in self.collect_side("base", SHA_A, [100.0, 101.0, 99.0]):
            result = self.cli(
                "record-run", "--record", str(self.record), "--experiment", "setup",
                "--attempt", "1", "--run-id", run_id, "--side", "baseline",
                "--evidence", str(path),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        for run_id, path in self.collect_side("cand", SHA_B, [90.0, 91.0, 89.0]):
            result = self.cli(
                "record-run", "--record", str(self.record), "--experiment", "setup",
                "--attempt", "1", "--run-id", run_id, "--side", "candidate",
                "--evidence", str(path),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        compared = self.cli(
            "compare",
            "--baseline", str(self.tmp / "evidence-base-0.json"),
            "--candidate", str(self.tmp / "evidence-cand-0.json"),
        )
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertTrue(json.loads(compared.stdout)["comparable"])
        screened = self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--plan", "screening",
        )
        self.assertEqual(navigate(json.loads(screened.stdout), "result"), "better")
        self.assertEqual(navigate(self.load_record(), "experiments", "setup", "accepted", "revision"), SHA_A)
        registered = self.cli(
            "register-confirmation", "--record", str(self.record),
            "--experiment", "setup", "--attempt", "1",
        )
        self.assertEqual(registered.returncode, 0, registered.stderr)
        for run_id, path in self.collect_side("confirm-base", SHA_A, [102.0, 98.0, 100.0]):
            result = self.cli(
                "record-run", "--record", str(self.record), "--experiment", "setup",
                "--attempt", "1", "--run-id", run_id, "--side", "baseline",
                "--evidence", str(path),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        for run_id, path in self.collect_side("confirm-cand", SHA_B, [92.0, 88.0, 90.0]):
            result = self.cli(
                "record-run", "--record", str(self.record), "--experiment", "setup",
                "--attempt", "1", "--run-id", run_id, "--side", "candidate",
                "--evidence", str(path),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        confirmed = self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--plan", "confirmation",
        )
        self.assertEqual(json.loads(confirmed.stdout)["result"], "better")
        record = self.load_record()
        entry = as_test_object(navigate(record, "experiments", "setup"), "setup experiment")
        self.assertEqual(navigate(entry, "accepted", "revision"), SHA_B)
        self.assertEqual(navigate(as_test_object(navigate_list(entry, "attempts")[0], "attempt"), "status"), "accepted")
        status = self.cli("status", "--record", str(self.record))
        summary = as_test_object(json.loads(status.stdout), "status summary")
        self.assertEqual(navigate_list(summary, "experiments", "setup", "open_attempts"), [])


class CIGateTest(unittest.TestCase):
    def test_check_workflow_runs_campaign_tests(self) -> None:
        workflow = (ROOT / ".github/workflows/check.yml").read_text()
        self.assertIn("scripts/test_ci_campaign.py", workflow)


if __name__ == "__main__":
    unittest.main()
