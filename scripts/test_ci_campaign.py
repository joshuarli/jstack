#!/usr/bin/env python3
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts/ci-campaign"
FIXTURES = ROOT / "scripts/fixtures/ci-campaign"
WORK = ROOT / ".work/tmp"

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40


def run_cli(workdir, *args):
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=120,
    )


def write_evidence(path, wall, scenario="backend-selected", complete=True, run_id="run"):
    path.write_text(
        json.dumps(
            {
                "schema": 1,
                "scenario": scenario,
                "trigger": "2026-12-02T00:43:11Z",
                "head": SHA_A,
                "base": SHA_B,
                "merge_revision": None,
                "runner_class": "ubuntu-24.04-arm",
                "cache": "cache-1",
                "coverage": "cov-1",
                "balancer": "bal-1",
                "selection": "sel-1",
                "shards": "3",
                "sources_complete": {"jobs": True, "checks": True, "statuses": True},
                "gates": {},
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
                "collected_at": "2026-12-02T01:00:00Z",
            }
        )
        + "\n"
    )


class CampaignTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-test-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.record = self.tmp / "campaign.json"

    def cli(self, *args):
        return run_cli(self.tmp, *args)

    def load_record(self):
        return json.loads(self.record.read_text())

    def init_campaign(self):
        result = self.cli(
            "init", "--record", str(self.record), "--campaign", "ci", "--objective", "cut wall time"
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def add_experiment(self, name="setup", baseline=SHA_A):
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

    def record_side(self, experiment, attempt, side, walls, start=0):
        for index, wall in enumerate(walls):
            path = self.tmp / ("evidence-%s-%d.json" % (side, start + index))
            write_evidence(path, wall)
            result = self.cli(
                "record-run",
                "--record", str(self.record),
                "--experiment", experiment,
                "--attempt", str(attempt),
                "--run-id", "%s-%d" % (side, start + index),
                "--side", side,
                "--evidence", str(path),
            )
            self.assertEqual(result.returncode, 0, result.stderr)


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-collect-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def test_sentry_backend_run_collects_all_required_gates(self):
        out = self.tmp / "evidence.json"
        required = self.tmp / "required.json"
        entries = json.loads((FIXTURES / "sentry-required.json").read_text())
        entries.append({"context": "backend migration tests", "app": "github-actions"})
        required.write_text(json.dumps(entries))
        result = run_cli(
            self.tmp,
            "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs-page1.json"),
            "--jobs", str(FIXTURES / "sentry-backend-jobs-page2.json"),
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(required),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--contract-digest", "contract-1",
            "--runner-class", "ubuntu-24.04-arm",
            "--coverage", "cov-latest",
            "--balancer", "bal-latest",
            "--selection", "sel-1",
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(out.read_text())
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(evidence["unobserved"], [])
        self.assertEqual(evidence["gates"]["Backend"]["state"], "success")
        self.assertEqual(evidence["gates"]["getsentry / backend"]["state"], "success")
        self.assertEqual(evidence["gates"]["getsentry / backend"]["via"], "check-runs")
        self.assertIn("backend migration tests", evidence["skipped"])
        fixture_jobs = json.loads((FIXTURES / "sentry-backend-jobs.json").read_text())["jobs"]
        from datetime import datetime

        def moment(value):
            return datetime.fromisoformat(value.replace("Z", "+00:00"))

        summed = sum(
            (moment(job["completed_at"]) - moment(job["started_at"])).total_seconds()
            for job in fixture_jobs
        )
        self.assertLess(evidence["wall_s"], summed)
        critical = evidence["gates"][evidence["critical_gate"]]
        self.assertEqual(
            evidence["wall_s"],
            (
                moment(critical["completed_at"])
                - moment("2026-12-02T00:43:11Z")
            ).total_seconds(),
        )
        self.assertEqual(
            evidence["sources_complete"], {"jobs": True, "checks": True, "statuses": True}
        )

    def test_missing_page_is_incomplete_not_zero(self):
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp,
            "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs-page1.json"),
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--total-jobs", "16",
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(out.read_text())
        self.assertEqual(evidence["sources_complete"]["jobs"], False)
        self.assertFalse(evidence["complete_run"])

    def test_retries_stay_separate_attempts(self):
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp,
            "collect",
            "--jobs", str(FIXTURES / "retry-jobs.json"),
            "--checks", str(FIXTURES / "retry-checks.json"),
            "--statuses", str(FIXTURES / "retry-statuses.json"),
            "--required", str(FIXTURES / "retry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(out.read_text())
        gate = evidence["gates"]["Backend"]
        self.assertEqual(gate["state"], "success")
        self.assertEqual(gate["attempts"], 2)

    def test_missing_external_gate_is_unobserved(self):
        checks = json.loads((FIXTURES / "sentry-check-runs.json").read_text())
        checks["check_runs"] = [
            item for item in checks["check_runs"] if item["name"] != "getsentry / backend"
        ]
        checks["total_count"] = len(checks["check_runs"])
        partial = self.tmp / "checks-partial.json"
        partial.write_text(json.dumps(checks))
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp,
            "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(partial),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(out.read_text())
        self.assertEqual(evidence["gates"]["getsentry / backend"]["state"], "unobserved")
        self.assertIn("getsentry / backend", evidence["unobserved"])
        self.assertIsNone(evidence["wall_s"])
        self.assertFalse(evidence["complete_run"])

    def test_jstack_minimal_run_collects(self):
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp,
            "collect",
            "--jobs", str(FIXTURES / "jstack-check-jobs.json"),
            "--checks", str(FIXTURES / "jstack-check-runs.json"),
            "--statuses", str(FIXTURES / "jstack-statuses.json"),
            "--required", str(FIXTURES / "jstack-required.json"),
            "--trigger", "2026-12-01T23:42:04Z",
            "--scenario", "release-gate",
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(out.read_text())
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(evidence["gates"]["check"]["state"], "success")
        self.assertIsNotNone(evidence["wall_s"])


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-compare-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.baseline = self.tmp / "baseline.json"
        self.candidate = self.tmp / "candidate.json"
        write_evidence(self.baseline, 600.0)
        write_evidence(self.candidate, 540.0)

    def test_identical_shape_compares(self):
        result = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate)
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["comparable"])
        self.assertEqual(report["delta_s"], -60.0)

    def test_different_runner_class_is_incompatible(self):
        candidate = json.loads(self.candidate.read_text())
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
        report = json.loads(out.read_text())
        self.assertFalse(report["comparable"])
        self.assertIn("runner_class", report["differing"])
        self.assertNotIn("delta_s", report)

    def test_incomplete_evidence_is_incompatible(self):
        write_evidence(self.candidate, 540.0, complete=False)
        result = run_cli(
            self.tmp, "compare", "--baseline", str(self.baseline), "--candidate", str(self.candidate)
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("incomplete", json.loads(result.stdout))


class DecideTest(CampaignTest):
    def test_clear_win_advances_accepted(self):
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0])
        self.record_side("setup", 1, "candidate", [90.0, 90.0, 90.0])
        result = self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup", "--attempt", "1"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"], "better")
        record = self.load_record()
        self.assertEqual(record["experiments"]["setup"]["accepted"]["revision"], SHA_B)
        self.assertEqual(record["experiments"]["setup"]["attempts"][0]["status"], "accepted")

    def test_interval_inside_threshold_is_not_a_win(self):
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [100.0, 100.0, 100.0, 102.0, 98.0])
        self.record_side("setup", 1, "candidate", [94.0, 94.0, 94.0, 78.0, 110.0])
        result = self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup", "--attempt", "1"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["result"], "inconclusive")
        detail = report["detail"]
        self.assertGreaterEqual(detail["improvement"], detail["threshold"])
        self.assertLess(detail["improvement_interval"][0], detail["threshold"])
        record = self.load_record()
        self.assertEqual(record["experiments"]["setup"]["accepted"]["revision"], SHA_A)


class StaleProposalTest(CampaignTest):
    def test_stale_but_edited_proposal_is_rejected_and_retained(self):
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A, "--hypothesis", "improve x",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [200.0, 200.0, 200.0])
        self.record_side("setup", 1, "candidate", [150.0, 150.0, 150.0])
        result = self.cli(
            "decide", "--record", str(self.record), "--experiment", "setup", "--attempt", "1"
        )
        self.assertEqual(json.loads(result.stdout)["result"], "better")
        stale = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_C, "--base-rev", SHA_A, "--hypothesis", "improve y",
        )
        self.assertEqual(stale.returncode, 1, stale.stdout)
        self.assertIn("stale proposal", stale.stderr)
        record = self.load_record()
        entry = record["experiments"]["setup"]
        self.assertEqual(entry["accepted"]["revision"], SHA_B)
        rejected = entry["attempts"][-1]
        self.assertEqual(rejected["status"], "rejected-stale")
        self.assertEqual(rejected["candidate_revision"], SHA_C)
        self.assertEqual(rejected["base_revision"], SHA_A)

    def test_stale_proposal_can_rebase_or_branch(self):
        self.init_campaign()
        self.add_experiment()
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.record_side("setup", 1, "baseline", [200.0, 200.0, 200.0])
        self.record_side("setup", 1, "candidate", [150.0, 150.0, 150.0])
        self.cli("decide", "--record", str(self.record), "--experiment", "setup", "--attempt", "1")
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_C, "--base-rev", SHA_A, "--rebase",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.load_record()
        rebased = record["experiments"]["setup"]["attempts"][-1]
        self.assertEqual(rebased["status"], "proposed")
        self.assertEqual(rebased["base_revision"], SHA_B)
        result = self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_C, "--base-rev", SHA_A, "--as-branch", "setup-y",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.load_record()
        branched = record["experiments"]["setup-y"]
        self.assertEqual(branched["accepted"]["revision"], SHA_A)
        self.assertIn("setup", branched["competes_with"])
        self.assertEqual(record["experiments"]["setup"]["accepted"]["revision"], SHA_B)


class RecordRunTest(CampaignTest):
    def test_reattach_does_not_duplicate(self):
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        path = self.tmp / "evidence-base-0.json"
        write_evidence(path, 100.0)
        first = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline", "--evidence", str(path),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline", "--evidence", str(path),
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("reattached", second.stdout)
        record = self.load_record()
        entry = record["experiments"]["setup"]
        self.assertEqual(len(entry["attempts"][0]["runs"]), 1)
        self.assertEqual(entry["budget"]["spent_runs"], 1)

    def test_frozen_branch_refuses_measurement(self):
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
        write_evidence(path, 100.0)
        result = self.cli(
            "record-run", "--record", str(self.record), "--experiment", "setup",
            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
            "--evidence", str(path), "--branch", "exp/setup",
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("frozen", result.stderr)

    def test_combine_records_composition_for_remeasure(self):
        self.init_campaign()
        self.add_experiment(name="setup", baseline=SHA_A)
        self.add_experiment(name="frontend", baseline=SHA_A)
        result = self.cli(
            "combine", "--record", str(self.record), "--experiment", "setup",
            "--from-experiment", "setup", "--from-experiment", "frontend", "--base", SHA_A,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.load_record()
        self.assertEqual(len(record["combinations"]), 1)
        combination = record["combinations"][0]
        self.assertTrue(combination["needs_remeasure"])
        self.assertEqual(record["experiments"]["setup"]["disposition"], "confirm")

    def test_status_and_context_resume_brief(self):
        self.init_campaign()
        self.add_experiment()
        self.cli(
            "propose", "--record", str(self.record), "--experiment", "setup",
            "--candidate-rev", SHA_B, "--base-rev", SHA_A,
        )
        status = self.cli("status", "--record", str(self.record))
        self.assertEqual(status.returncode, 0, status.stderr)
        summary = json.loads(status.stdout)
        self.assertEqual(summary["experiments"]["setup"]["pending_attempts"], [1])
        context = self.cli("context", "--record", str(self.record))
        self.assertEqual(context.returncode, 0, context.stderr)
        self.assertIn("reconcile remote runs", context.stdout)


if __name__ == "__main__":
    unittest.main()
