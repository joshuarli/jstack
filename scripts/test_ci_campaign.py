#!/usr/bin/env python3
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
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
WORK_SPEC: TestObject = {"jobs": ["backend test (*)"]}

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
    return (base + timedelta(seconds=seconds)).isoformat(timespec="microseconds").replace("+00:00", "Z")


def now_iso() -> str:
    return iso_moment(datetime.now(UTC), 0)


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


def run_url(repo: str, run: int) -> str:
    return "https://api.github.com/repos/" + repo + "/actions/runs/" + str(run)


def job_row(job_id: int, name: str, head: str, run: int, created: str, started: str | None,
            completed: str | None, conclusion: str | None = "success", status: str = "completed",
            attempt: int = 1, repo: str = REPO) -> TestObject:
    return {
        "id": job_id, "name": name, "status": status, "conclusion": conclusion,
        "created_at": created, "started_at": started, "completed_at": completed,
        "run_id": run, "run_attempt": attempt, "run_url": run_url(repo, run),
        "head_sha": head, "labels": ["ubuntu-24.04-arm"], "steps": [],
    }


def write_evidence(path: Path, wall: float, head: str = SHA_A, run: int = 1,
                   scenario: str = "backend-selected", complete: bool = True,
                   contract: str = "contract-1", runner: str = "ubuntu-24.04-arm",
                   repo: str = REPO, created: str | None = None) -> None:
    created_at = created if created is not None else now_iso()
    job = job_row(run * 10, "backend test (0)", head, run, created_at, created_at, created_at, repo=repo)
    path.write_text(
        json.dumps(
            {
                "schema": 3,
                "scenario": scenario,
                "contract_digest": contract,
                "trigger": created_at,
                "head": head,
                "base": SHA_B,
                "merge_revision": None,
                "runner_class": runner,
                "cache": "cache-1",
                "coverage": "cov-1",
                "balancer": "bal-1",
                "selection": "sel-1",
                "shards": "3",
                "provider": {"repo": repo, "run_id": str(run), "run_attempt": 1, "head_sha": head,
                             "created_at": created_at, "job_ids": [run * 10]},
                "collections": [{"endpoint": "jobs", "scope": repo + "/actions/runs/" + str(run),
                                 "total": 1, "rows": 1, "complete": True}],
                "gates": {},
                "constituents": {"jobs": [job], "skipped_jobs": [], "check_runs": []},
                "unobserved": [] if complete else ["Backend"],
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
                "work": {"expected": WORK_SPEC, "expected_digest": "work-1", "missing": [],
                         "executed": True if complete else None, "tests": None, "correctness": None},
                "complete_run": complete,
                "readiness": {
                    "results_known": complete,
                    "acceptable": complete,
                    "completions_known": complete,
                    "work_executed": True if complete else None,
                },
                "collected_at": "2026-12-02T01:00:00Z",
            }
        )
        + "\n"
    )


def edit_json(path: Path, change: dict[str, TestJson]) -> None:
    value = as_test_object(json.loads(path.read_text()), str(path))
    value.update(change)
    path.write_text(json.dumps(value))


class ProviderRun:
    """Raw GitHub API dumps for one synthetic workflow run whose jobs back required check runs."""

    def __init__(self, tmp: Path, prefix: str, head: str, wall: float, run: int,
                 repo: str = REPO, test_conclusion: str = "success",
                 gate_status: str = "completed") -> None:
        self.tmp = tmp
        self.prefix = prefix
        self.head = head
        self.run = run
        self.repo = repo
        self.trigger = datetime.now(UTC) + timedelta(seconds=1)
        created = iso_moment(self.trigger, 0)
        test_done = iso_moment(self.trigger, wall - 5) if test_conclusion != "skipped" else iso_moment(self.trigger, 2)
        finished = gate_status == "completed"
        backend_done = iso_moment(self.trigger, wall) if finished else None
        jobs = [
            job_row(run * 10 + 1, "backend test (0)", head, run, created, iso_moment(self.trigger, 2),
                    test_done, conclusion=test_conclusion, repo=repo),
            job_row(run * 10 + 2, "Backend", head, run, created, iso_moment(self.trigger, wall - 4),
                    backend_done, conclusion="success" if finished else None, status=gate_status, repo=repo),
        ]
        checks: list[TestJson] = [{
            "id": job["id"], "name": job["name"], "head_sha": head, "status": job["status"],
            "conclusion": job["conclusion"], "started_at": job["started_at"],
            "completed_at": job["completed_at"], "app": {"slug": "github-actions"},
        } for job in jobs]
        job_rows: list[TestJson] = list(jobs)
        self.jobs = self.write("jobs", {"total_count": len(jobs), "jobs": job_rows})
        self.checks = self.write("checks", {"total_count": len(checks), "check_runs": checks})
        self.statuses = self.write("statuses", [])
        self.required = self.write("required", [{"context": "Backend", "app": "github-actions"}])
        self.work = self.write("work", WORK_SPEC)

    def write(self, name: str, value: TestJson) -> Path:
        path = self.tmp / (self.prefix + "-" + name + ".json")
        path.write_text(json.dumps(value))
        return path

    def collect(self, out: Path, *extra: str, run_id: str | None = None,
                repo: str | None = None) -> subprocess.CompletedProcess[str]:
        return run_cli(
            self.tmp, "collect",
            "--jobs", str(self.jobs),
            "--checks", str(self.checks),
            "--statuses", str(self.statuses),
            "--required", str(self.required),
            "--trigger", iso_moment(self.trigger, 0),
            "--scenario", "backend-selected",
            "--repo", repo if repo is not None else self.repo,
            "--run-id", run_id if run_id is not None else str(self.run),
            "--head", self.head,
            "--contract-digest", "contract-1",
            "--runner-class", "ubuntu-24.04-arm",
            "--expected-work", str(self.work),
            "--out", str(out),
            *extra,
        )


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


def git_merge(root: Path, first: str, second: str) -> str:
    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, timeout=60, check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()
    git("checkout", "-q", first)
    git("merge", "-q", "-s", "ours", "--no-edit", second)
    (root / "vals.txt").write_text("50 1\n")
    git("commit", "-qam", "compose")
    return git("rev-parse", "HEAD")


class CampaignTest(unittest.TestCase):
    @override
    def setUp(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-test-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.record = self.tmp / "campaign.json"
        self.next_run = 100

    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return run_cli(self.tmp, *args)

    def load_record(self) -> TestObject:
        return as_test_object(json.loads(self.record.read_text()), "campaign record")

    def attempt(self, number: int, experiment: str = "setup") -> TestObject:
        attempts = navigate_list(self.load_record(), "experiments", experiment, "attempts")
        return as_test_object(attempts[number - 1], "attempt")

    def accepted(self, experiment: str = "setup") -> str:
        return field_str(self.load_record(), "experiments", experiment, "accepted", "revision")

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
            "--budget-runs", "40",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def propose(self, candidate: str, base: str, *extra: str,
                experiment: str = "setup") -> subprocess.CompletedProcess[str]:
        return self.cli(
            "propose", "--record", str(self.record), "--experiment", experiment,
            "--candidate-rev", candidate, "--base-rev", base, *extra,
        )

    def record_run(self, attempt: int, label: str, side: str, path: Path,
                   experiment: str = "setup") -> subprocess.CompletedProcess[str]:
        return self.cli(
            "record-run", "--record", str(self.record), "--experiment", experiment,
            "--attempt", str(attempt), "--run-id", label, "--side", side, "--evidence", str(path),
        )

    def record_side(self, attempt: int, side: str, walls: list[float], head: str,
                    experiment: str = "setup", repo: str = REPO) -> list[tuple[str, Path]]:
        recorded = []
        for wall in walls:
            self.next_run += 1
            label = "%s-%d" % (side, self.next_run)
            path = self.tmp / ("evidence-%s.json" % label)
            write_evidence(path, wall, head=head, run=self.next_run, repo=repo)
            result = self.record_run(attempt, label, side, path, experiment=experiment)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            recorded.append((label, path))
        return recorded

    def decide(self, attempt: int = 1, plan: str = "screening",
               experiment: str = "setup") -> subprocess.CompletedProcess[str]:
        return self.cli(
            "decide", "--record", str(self.record), "--experiment", experiment,
            "--attempt", str(attempt), "--plan", plan,
        )

    def register(self, attempt: int = 1, *extra: str, experiment: str = "setup") -> subprocess.CompletedProcess[str]:
        return self.cli(
            "register-confirmation", "--record", str(self.record),
            "--experiment", experiment, "--attempt", str(attempt), *extra,
        )

    def result_of(self, completed: subprocess.CompletedProcess[str]) -> str:
        return field_str(json.loads(completed.stdout), "result")

    def screen(self, attempt: int, base: str, candidate: str, base_wall: float = 100.0,
               cand_wall: float = 70.0, experiment: str = "setup") -> list[tuple[str, Path]]:
        runs = self.record_side(attempt, "baseline", [base_wall, base_wall + 1, base_wall - 1], base,
                                experiment=experiment)
        runs += self.record_side(attempt, "candidate", [cand_wall, cand_wall + 1, cand_wall - 1], candidate,
                                 experiment=experiment)
        screened = self.decide(attempt, experiment=experiment)
        self.assertEqual(self.result_of(screened), "better", screened.stdout + screened.stderr)
        return runs

    def confirm(self, attempt: int, base: str, candidate: str, base_wall: float = 100.0,
                cand_wall: float = 70.0, experiment: str = "setup") -> subprocess.CompletedProcess[str]:
        registered = self.register(attempt, experiment=experiment)
        self.assertEqual(registered.returncode, 0, registered.stderr)
        self.record_side(attempt, "baseline", [base_wall + 2, base_wall - 2, base_wall], base, experiment=experiment)
        self.record_side(attempt, "candidate", [cand_wall + 2, cand_wall - 2, cand_wall], candidate,
                         experiment=experiment)
        return self.decide(attempt, plan="confirmation", experiment=experiment)

    def collect_side(self, attempt: int, side: str, head: str, walls: list[float]) -> list[tuple[str, Path]]:
        recorded = []
        for wall in walls:
            self.next_run += 1
            label = "%s-%d" % (side, self.next_run)
            provider = ProviderRun(self.tmp, label, head, wall, run=self.next_run)
            out = self.tmp / ("evidence-%s.json" % label)
            collected = provider.collect(out)
            self.assertEqual(collected.returncode, 0, collected.stderr)
            result = self.record_run(attempt, label, side, out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            recorded.append((label, out))
        return recorded

    def git_campaign(self) -> tuple[Path, str, str, str]:
        repo = self.tmp / "lineage-repo"
        revision_a, revision_b, revision_c = make_git_repo(repo)
        self.init_campaign()
        self.add_experiment(baseline=revision_a)
        return repo, revision_a, revision_b, revision_c

    def accept(self, repo: Path, base: str, candidate: str, attempt: int, experiment: str = "setup") -> None:
        proposed = self.propose(candidate, base, "--repo", str(repo), experiment=experiment)
        self.assertEqual(proposed.returncode, 0, proposed.stderr)
        self.screen(attempt, base, candidate, experiment=experiment)
        confirmed = self.confirm(attempt, base, candidate, experiment=experiment)
        self.assertEqual(self.result_of(confirmed), "better", confirmed.stdout + confirmed.stderr)
        self.assertEqual(self.accepted(experiment), candidate)


class CollectTest(unittest.TestCase):
    @override
    def setUp(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-collect-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def write(self, name: str, value: TestJson) -> Path:
        path = self.tmp / name
        path.write_text(json.dumps(value))
        return path

    def sentry_collect(self, out: Path, *extra: str, required: Path | None = None,
                       jobs: tuple[str, ...] = ("page1", "page2"), repo: str = "getsentry/sentry",
                       run_id: str = "46781258758", head: str = SENTRY_HEAD) -> subprocess.CompletedProcess[str]:
        files = {
            "page1": FIXTURES / "sentry-backend-jobs-page1.json",
            "page2": FIXTURES / "sentry-backend-jobs-page2.json",
            "full": FIXTURES / "sentry-backend-jobs.json",
        }
        args: list[str] = []
        for page in jobs:
            args += ["--jobs", str(files[page])]
        return run_cli(
            self.tmp,
            "collect",
            *args,
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(required or (FIXTURES / "sentry-required.json")),
            "--trigger", "2026-12-02T00:43:11Z",
            "--scenario", "backend-selected",
            "--repo", repo,
            "--run-id", run_id,
            "--head", head,
            "--out", str(out),
            *extra,
        )

    def collect_rows(self, jobs: list[TestObject], checks: list[TestObject], run_id: str,
                     *extra: str, required: TestJson = None, total: int | None = None) -> TestObject:
        job_pages: list[str] = []
        runs = sorted({int(str(job["run_id"])) for job in jobs})
        for run in runs:
            rows: list[TestJson] = [job for job in jobs if job["run_id"] == run]
            page = self.write("jobs-%d.json" % run, {"total_count": total if total is not None else len(rows),
                                                      "jobs": rows})
            job_pages += ["--jobs", str(page)]
        check_rows: list[TestJson] = list(checks)
        checks_file = self.write("checks.json", {"total_count": len(checks), "check_runs": check_rows})
        statuses = self.write("statuses.json", [])
        required_file = self.write("required.json", required if required is not None
                                   else [{"context": "Backend", "app": "github-actions"}])
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect", *job_pages,
            "--checks", str(checks_file), "--statuses", str(statuses), "--required", str(required_file),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", REPO, "--run-id", run_id, "--head", SHA_A, "--out", str(out), *extra,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return as_test_object(json.loads(out.read_text()), "evidence")

    def test_sentry_backend_run_collects_all_required_gates(self) -> None:
        out = self.tmp / "evidence.json"
        required = self.tmp / "required.json"
        entries = json.loads((FIXTURES / "sentry-required.json").read_text())
        entries.append({"context": "backend migration tests", "app": "github-actions"})
        required.write_text(json.dumps(entries))
        work = self.write("work.json", {"jobs": ["backend test (*)", "select tests"]})
        result = self.sentry_collect(out, "--expected-work", str(work), required=required)
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(evidence["unobserved"], [])
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "success")
        self.assertEqual(navigate(evidence, "gates", "Backend", "attempts"), 1)
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "state"), "success")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "via"), "check-runs")
        self.assertIn("backend migration tests", navigate_list(evidence, "skipped"))
        provider = as_test_object(navigate(evidence, "provider"), "provider")
        self.assertEqual((provider["repo"], provider["run_id"], provider["run_attempt"]),
                         ("getsentry/sentry", "46781258758", 1))
        self.assertEqual(len(navigate_list(provider, "job_ids")), 16)
        self.assertEqual(provider["created_at"], "2026-12-02T00:43:11Z")
        constituents = as_test_object(navigate(evidence, "constituents"), "constituents")
        self.assertIn("backend migration tests", navigate_list(constituents, "skipped_jobs"))
        first_job = as_test_object(navigate_list(constituents, "jobs")[0], "job")
        self.assertEqual((first_job["run_id"], first_job["run_attempt"], first_job["head_sha"]),
                         (46781258758, 1, SENTRY_HEAD))
        self.assertEqual(navigate(evidence, "work", "executed"), True)
        self.assertEqual(navigate(evidence, "readiness"), {
            "results_known": True, "acceptable": True,
            "completions_known": True, "work_executed": True,
        })
        critical = as_test_object(navigate(evidence, "gates", field_str(evidence, "critical_gate")), "gate")

        def moment(value: str) -> datetime:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))

        self.assertEqual(
            navigate(evidence, "wall_s"),
            (moment(field_str(critical, "completed_at")) - moment("2026-12-02T00:43:11Z")).total_seconds(),
        )

    def test_missing_page_is_incomplete_not_zero(self) -> None:
        out = self.tmp / "evidence.json"
        result = self.sentry_collect(out, jobs=("page1",))
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        jobs = as_test_object(navigate_list(evidence, "collections")[0], "jobs collection")
        self.assertEqual((jobs["scope"], jobs["total"], jobs["rows"], jobs["complete"]),
                         ("getsentry/sentry/actions/runs/46781258758", 16, 8, False))
        self.assertFalse(evidence["complete_run"])

    def test_duplicate_page_is_rejected(self) -> None:
        result = self.sentry_collect(self.tmp / "evidence.json", jobs=("page1", "page1"))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("duplicate", result.stderr)

    def test_mixed_revision_rows_are_rejected(self) -> None:
        result = self.sentry_collect(self.tmp / "evidence.json", head=JSTACK_HEAD)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("dumps identify", result.stderr)

    def test_collect_requires_job_receipts(self) -> None:
        result = run_cli(
            self.tmp, "collect",
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", "getsentry/sentry", "--run-id", "46781258758", "--head", SENTRY_HEAD,
            "--out", str(self.tmp / "evidence.json"),
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("--jobs", result.stderr)

    def test_selectors_must_match_receipts(self) -> None:
        for selector, value, message in (("--run-id", "999", "names no run"),
                                         ("--repo", "wrong/repo", "does not match"),
                                         ("--run-attempt", "99", "not the governing attempt")):
            with self.subTest(selector=selector):
                extra = ("--run-attempt", value) if selector == "--run-attempt" else ()
                result = self.sentry_collect(
                    self.tmp / "evidence.json", *extra,
                    run_id=value if selector == "--run-id" else "46781258758",
                    repo=value if selector == "--repo" else "getsentry/sentry",
                )
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(message, result.stderr)

    def test_trigger_after_first_job_is_rejected(self) -> None:
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(FIXTURES / "sentry-check-runs.json"),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:50:00Z", "--scenario", "backend-selected",
            "--repo", "getsentry/sentry", "--run-id", "46781258758", "--head", SENTRY_HEAD,
            "--out", str(self.tmp / "evidence.json"),
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("is after run", result.stderr)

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
            "--repo", REPO, "--run-id", "900", "--head", SHA_A, "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        gate = as_test_object(navigate(evidence, "gates", "Backend"), "Backend gate")
        self.assertEqual(navigate(gate, "state"), "success")
        self.assertEqual(navigate(gate, "attempts"), 2)
        self.assertEqual(navigate(evidence, "provider", "run_attempt"), 2)
        self.assertEqual(navigate(evidence, "provider", "job_ids"), [502])

    def test_actions_job_and_its_check_run_are_one_observation(self) -> None:
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "jstack-check-jobs.json"),
            "--checks", str(FIXTURES / "jstack-check-runs.json"),
            "--statuses", str(FIXTURES / "jstack-statuses.json"),
            "--required", str(FIXTURES / "jstack-required.json"),
            "--trigger", "2026-12-01T23:42:04Z",
            "--scenario", "release-gate",
            "--repo", "joshuarli/jstack", "--run-id", "46772246417", "--head", JSTACK_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(navigate(evidence, "gates", "check", "attempts"), 1)
        self.assertIsNone(navigate(evidence, "work", "executed"))

    def test_pagination_completeness_is_per_run(self) -> None:
        created = "2026-12-02T00:43:11Z"
        jobs = [
            job_row(1001, "Backend", SHA_A, 100, created, "2026-12-02T00:43:20Z", "2026-12-02T00:44:20Z"),
            job_row(2001, "Frontend", SHA_A, 200, created, "2026-12-02T00:43:20Z", "2026-12-02T00:44:30Z"),
        ]
        page_100 = self.write("jobs-100.json", {"total_count": 2, "jobs": [jobs[0]]})
        page_200 = self.write("jobs-200.json", {"total_count": 1, "jobs": [jobs[1]]})
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect", "--jobs", str(page_100), "--jobs", str(page_200),
            "--checks", str(self.write("checks.json", {"total_count": 0, "check_runs": []})),
            "--statuses", str(self.write("statuses.json", [])),
            "--required", str(self.write("required.json", [{"context": "Backend", "app": "github-actions"},
                                                           {"context": "Frontend", "app": "github-actions"}])),
            "--trigger", created, "--scenario", "backend-selected",
            "--repo", REPO, "--run-id", "100", "--head", SHA_A, "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        states = {field_str(item, "scope"): navigate(item, "complete")
                  for item in navigate_list(evidence, "collections") if navigate(item, "endpoint") == "jobs"}
        self.assertEqual(states, {REPO + "/actions/runs/100": False, REPO + "/actions/runs/200": True})
        self.assertFalse(evidence["complete_run"])

    def test_page_spanning_runs_is_rejected(self) -> None:
        created = "2026-12-02T00:43:11Z"
        page = self.write("jobs.json", {"total_count": 2, "jobs": [
            job_row(1001, "Backend", SHA_A, 100, created, created, created),
            job_row(2001, "Backend", SHA_A, 200, created, created, created),
        ]})
        result = run_cli(
            self.tmp, "collect", "--jobs", str(page),
            "--checks", str(self.write("checks.json", {"total_count": 0, "check_runs": []})),
            "--statuses", str(self.write("statuses.json", [])),
            "--required", str(self.write("required.json", [{"context": "Backend"}])),
            "--trigger", created, "--scenario", "backend-selected",
            "--repo", REPO, "--run-id", "100", "--head", SHA_A, "--out", str(self.tmp / "e.json"),
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("spans provider runs", result.stderr)

    def test_missing_external_gate_is_unobserved(self) -> None:
        checks = as_test_object(json.loads((FIXTURES / "sentry-check-runs.json").read_text()), "checks fixture")
        kept: list[TestJson] = [item for item in navigate_list(checks, "check_runs")
                                if navigate(item, "name") != "getsentry / backend"]
        checks["check_runs"] = kept
        checks["total_count"] = len(kept)
        partial = self.write("checks-partial.json", checks)
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(partial),
            "--statuses", str(FIXTURES / "sentry-statuses.json"),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", "getsentry/sentry", "--run-id", "46781258758", "--head", SENTRY_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "state"), "unobserved")
        self.assertIn("getsentry / backend", navigate_list(evidence, "unobserved"))
        self.assertIsNone(evidence["wall_s"])
        self.assertFalse(evidence["complete_run"])

    def test_spoofed_status_cannot_satisfy_external_gate(self) -> None:
        statuses = self.write("statuses-spoof.json", [{
            "context": "getsentry / backend", "state": "success",
            "target_url": "https://example.invalid/1",
            "creator": {"login": "vercel[bot]"},
            "created_at": "2026-12-02T00:44:00Z", "updated_at": "2026-12-02T00:45:00Z",
        }])
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect",
            "--jobs", str(FIXTURES / "sentry-backend-jobs.json"),
            "--checks", str(self.write("checks-empty.json", {"total_count": 0, "check_runs": []})),
            "--statuses", str(statuses),
            "--required", str(FIXTURES / "sentry-required.json"),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", "getsentry/sentry", "--run-id", "46781258758", "--head", SENTRY_HEAD,
            "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "getsentry / backend", "state"), "unobserved")
        self.assertFalse(evidence["complete_run"])

    def backend_job(self) -> TestObject:
        return job_row(10, "Backend", SHA_A, 100, "2026-12-02T00:43:11Z",
                       "2026-12-02T00:43:20Z", "2026-12-02T00:44:20Z")

    def test_running_check_supersedes_older_success(self) -> None:
        evidence = self.collect_rows([self.backend_job()], [{
            "id": 11, "name": "Backend", "head_sha": SHA_A, "status": "in_progress",
            "conclusion": None, "started_at": "2026-12-02T00:46:00Z",
            "completed_at": None, "app": {"slug": "github-actions"},
        }], "100")
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "running")
        self.assertFalse(evidence["complete_run"])
        self.assertIsNone(evidence["wall_s"])

    def test_queued_check_without_start_supersedes_older_success(self) -> None:
        evidence = self.collect_rows([self.backend_job()], [{
            "id": 12, "name": "Backend", "head_sha": SHA_A, "status": "queued",
            "conclusion": None, "started_at": None,
            "completed_at": None, "app": {"slug": "github-actions"},
        }], "100")
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "running")
        self.assertFalse(evidence["complete_run"])

    def test_unordered_queued_status_leaves_gate_unresolved(self) -> None:
        statuses = self.write("statuses-queued.json", [
            {"context": "Backend", "state": "success", "creator": {"login": "github-actions[bot]"},
             "created_at": "2026-12-02T00:44:00Z", "updated_at": "2026-12-02T00:45:00Z"},
            {"context": "Backend", "state": "pending", "creator": {"login": "github-actions[bot]"},
             "created_at": None, "updated_at": None},
        ])
        page = self.write("jobs.json", {"total_count": 1, "jobs": [
            job_row(10, "lint", SHA_A, 100, "2026-12-02T00:43:11Z", None, None)]})
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect", "--jobs", str(page),
            "--checks", str(self.write("checks.json", {"total_count": 0, "check_runs": []})),
            "--statuses", str(statuses),
            "--required", str(self.write("required.json", [{"context": "Backend", "app": "github-actions"}])),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", REPO, "--run-id", "100", "--head", SHA_A, "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "unresolved")
        self.assertFalse(evidence["complete_run"])

    def test_late_status_sets_wall_time(self) -> None:
        statuses = self.write("statuses-late.json", [{
            "id": 5, "context": "slow downstream", "state": "success",
            "creator": {"login": "github-actions[bot]"},
            "created_at": "2026-12-02T00:44:00Z", "updated_at": "2026-12-02T00:53:11Z",
        }])
        page = self.write("jobs.json", {"total_count": 1, "jobs": [self.backend_job()]})
        out = self.tmp / "evidence.json"
        result = run_cli(
            self.tmp, "collect", "--jobs", str(page),
            "--checks", str(self.write("checks.json", {"total_count": 0, "check_runs": []})),
            "--statuses", str(statuses),
            "--required", str(self.write("required.json", [{"context": "Backend", "app": "github-actions"},
                                                           {"context": "slow downstream", "app": "github-actions"}])),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", REPO, "--run-id", "100", "--head", SHA_A, "--out", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(evidence["wall_s"], 600.0)
        self.assertEqual(evidence["critical_gate"], "slow downstream")

    def test_same_context_different_apps_stay_distinct(self) -> None:
        evidence = self.collect_rows([self.backend_job()], [{
            "id": 12, "name": "Backend", "head_sha": SHA_A, "status": "completed",
            "conclusion": "failure", "started_at": "2026-12-02T00:43:25Z",
            "completed_at": "2026-12-02T00:45:20Z", "app": {"slug": "external-ci"},
        }], "100", required=[{"context": "Backend", "app": "github-actions"},
                             {"context": "Backend", "app": "external-ci"}])
        self.assertEqual(navigate(evidence, "gates", "Backend [github-actions]", "state"), "success")
        self.assertEqual(navigate(evidence, "gates", "Backend [external-ci]", "state"), "failure")
        self.assertFalse(evidence["complete_run"])

    def test_skipped_constituent_tests_do_not_count_as_executed_work(self) -> None:
        created = "2026-12-02T00:43:11Z"
        jobs = [
            job_row(10, "backend test (0)", SHA_A, 100, created, created, created, conclusion="skipped"),
            job_row(11, "Backend", SHA_A, 100, created, "2026-12-02T00:43:20Z", "2026-12-02T00:43:25Z"),
        ]
        work = self.write("work.json", WORK_SPEC)
        evidence = self.collect_rows(jobs, [], "100", "--expected-work", str(work))
        self.assertEqual(navigate(evidence, "gates", "Backend", "state"), "success")
        self.assertTrue(evidence["complete_run"])
        self.assertEqual(navigate(evidence, "work", "executed"), False)
        self.assertEqual(navigate(evidence, "work", "missing"), ["backend test (*)"])
        self.assertEqual(navigate(evidence, "readiness", "work_executed"), False)
        unknown = self.collect_rows(jobs, [], "100")
        self.assertIsNone(navigate(unknown, "work", "executed"))

    def test_conditional_skip_satisfies_an_alternative(self) -> None:
        out = self.tmp / "evidence.json"
        work = self.write("work.json", {"jobs": [["backend migration tests", "backend test (*)"]]})
        result = self.sentry_collect(out, "--expected-work", str(work))
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads(out.read_text()), "evidence")
        self.assertEqual(navigate(evidence, "work", "executed"), True)

    def collect_page(self, page: TestJson) -> subprocess.CompletedProcess[str]:
        return run_cli(
            self.tmp, "collect", "--jobs", str(self.write("jobs.json", page)),
            "--checks", str(self.write("checks.json", {"total_count": 0, "check_runs": []})),
            "--statuses", str(self.write("statuses.json", [])),
            "--required", str(self.write("required.json", [{"context": "Backend"}])),
            "--trigger", "2026-12-02T00:43:11Z", "--scenario", "backend-selected",
            "--repo", REPO, "--run-id", "100", "--head", SHA_A, "--out", str(self.tmp / "evidence.json"),
        )

    def test_malformed_receipts_are_usage_errors(self) -> None:
        good = self.backend_job()
        cases: list[tuple[str, TestObject, str]] = [
            ("timestamp", {**good, "created_at": "yesterday"}, "invalid timestamp"),
            ("name", {**good, "name": None}, "lacks a job name"),
        ]
        for name, row, message in cases:
            with self.subTest(name=name):
                result = self.collect_page({"total_count": 1, "jobs": [row]})
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_jobs_without_a_total_are_incomplete(self) -> None:
        result = self.collect_page([self.backend_job()])
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = as_test_object(json.loads((self.tmp / "evidence.json").read_text()), "evidence")
        self.assertEqual(navigate(navigate_list(evidence, "collections")[0], "complete"), False)
        self.assertFalse(evidence["complete_run"])

    def test_reserved_metric_override_is_rejected(self) -> None:
        metrics = self.write("metrics.json", {"wall_s": 1})
        result = self.sentry_collect(self.tmp / "evidence.json", "--metrics", str(metrics))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("wall_s", result.stderr)


class CompareTest(unittest.TestCase):
    @override
    def setUp(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=WORK, prefix="ci-campaign-compare-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.baseline = self.tmp / "baseline.json"
        self.candidate = self.tmp / "candidate.json"
        write_evidence(self.baseline, 600.0, head=SHA_A, run=1)
        write_evidence(self.candidate, 540.0, head=SHA_B, run=2)

    def compare(self, *extra: str) -> tuple[int, TestObject]:
        result = run_cli(self.tmp, "compare", "--baseline", str(self.baseline),
                         "--candidate", str(self.candidate), *extra)
        return result.returncode, as_test_object(json.loads(result.stdout), "comparison report")

    def test_identical_shape_compares(self) -> None:
        code, report = self.compare()
        self.assertEqual(code, 0, report)
        self.assertTrue(report["comparable"])
        self.assertEqual(report["delta_s"], -60.0)

    def test_bare_numbers_are_not_comparable(self) -> None:
        self.baseline.write_text(json.dumps({"wall_s": 100}))
        self.candidate.write_text(json.dumps({"wall_s": 70}))
        code, report = self.compare()
        self.assertEqual(code, 1)
        self.assertFalse(report["comparable"])
        self.assertTrue(any(isinstance(item, str) and "schema 3" in item for item in navigate_list(report, "incomplete")))

    def test_same_provider_execution_is_not_a_comparison(self) -> None:
        write_evidence(self.candidate, 540.0, head=SHA_B, run=1)
        code, report = self.compare()
        self.assertEqual(code, 1)
        self.assertIn("observation", navigate_list(report, "differing"))

    def test_shards_treatment_requires_identical_executed_tests(self) -> None:
        edit_json(self.candidate, {"shards": "7"})
        code, report = self.compare("--allow-differing", "shards")
        self.assertEqual(code, 1)
        self.assertIn("shards", navigate_list(report, "differing"))
        tests: TestJson = {"count": 3, "digest": "tests-1"}
        for path in (self.baseline, self.candidate):
            value = as_test_object(json.loads(path.read_text()), "evidence")
            as_test_object(value["work"], "work")["tests"] = tests
            path.write_text(json.dumps(value))
        code, report = self.compare("--allow-differing", "shards")
        self.assertEqual(code, 0, report)

    def test_selection_treatment_requires_correctness_oracle(self) -> None:
        edit_json(self.candidate, {"selection": "sel-2"})
        code, report = self.compare("--allow-differing", "selection")
        self.assertEqual(code, 1)
        self.assertIn("selection", navigate_list(report, "differing"))
        value = as_test_object(json.loads(self.candidate.read_text()), "evidence")
        as_test_object(value["work"], "work")["correctness"] = {"oracle": "full-suite-diff", "passed": True}
        self.candidate.write_text(json.dumps(value))
        code, report = self.compare("--allow-differing", "selection")
        self.assertEqual(code, 0, report)


class EligibilityParityTest(CampaignTest):
    """compare and the campaign must accept and reject the same baseline/candidate pairs."""

    def verdicts(self, change: dict[str, TestJson], treatments: tuple[str, ...] = (),
                 repo: str = REPO) -> tuple[bool, bool, str]:
        self.init_campaign()
        self.add_experiment()
        declared: list[str] = []
        allowed: list[str] = []
        for treatment in treatments:
            declared += ["--treatment", treatment]
            allowed += ["--allow-differing", treatment]
        self.assertEqual(self.propose(SHA_B, SHA_A, *declared).returncode, 0)
        baselines = self.record_side(1, "baseline", [100.0, 101.0, 99.0], SHA_A)
        admitted = True
        candidates: list[Path] = []
        for wall in (70.0, 71.0, 69.0):
            self.next_run += 1
            path = self.tmp / ("candidate-%d.json" % self.next_run)
            write_evidence(path, wall, head=SHA_B, run=self.next_run, repo=repo)
            edit_json(path, change)
            candidates.append(path)
            admitted = self.record_run(1, "candidate-%d" % self.next_run, "candidate", path).returncode == 0 and admitted
        compared = run_cli(self.tmp, "compare", "--baseline", str(baselines[0][1]),
                           "--candidate", str(candidates[0]), *allowed)
        decided = self.decide()
        campaign_ok = admitted and self.result_of(decided) == "better"
        return compared.returncode == 0, campaign_ok, compared.stdout + decided.stdout + decided.stderr

    def assert_parity(self, comparable: bool, change: dict[str, TestJson], treatments: tuple[str, ...] = (),
                      repo: str = REPO) -> None:
        compare_ok, campaign_ok, output = self.verdicts(change, treatments, repo)
        self.assertEqual(compare_ok, comparable, output)
        self.assertEqual(campaign_ok, comparable, output)

    def test_repository(self) -> None:
        self.assert_parity(False, {}, repo="other/repo")

    def test_scenario(self) -> None:
        self.assert_parity(False, {"scenario": "frontend"})

    def test_contract(self) -> None:
        self.assert_parity(False, {"contract_digest": "contract-2"})

    def test_environment(self) -> None:
        self.assert_parity(False, {"runner_class": "ubuntu-24.04-x64"})

    def test_completeness(self) -> None:
        self.assert_parity(False, {"collections": [{"endpoint": "jobs", "scope": "x", "total": 2, "rows": 1,
                                                     "complete": False}]})

    def test_undeclared_treatment(self) -> None:
        self.assert_parity(False, {"cache": "cache-2"})

    def test_declared_treatment(self) -> None:
        self.assert_parity(True, {"cache": "cache-2"}, ("cache",))

    def test_identical(self) -> None:
        self.assert_parity(True, {})


class DecideTest(CampaignTest):
    def test_screening_win_selects_without_advancing(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.assertEqual(self.propose(SHA_B, SHA_A).returncode, 0)
        self.screen(1, SHA_A, SHA_B)
        self.assertEqual(self.accepted(), SHA_A)
        self.assertEqual(self.attempt(1)["status"], "selected")
        self.assertEqual(navigate(self.attempt(1), "lineage", "status"), "unverified")

    def test_unverified_lineage_cannot_enter_confirmation(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        self.screen(1, SHA_A, SHA_B)
        refused = self.register()
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("lineage is unverified", refused.stderr)
        self.assertEqual(self.attempt(1)["status"], "selected")

    def test_confirmation_flow_accepts(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        attempt = self.attempt(1)
        self.assertEqual(attempt["status"], "accepted")
        self.assertEqual(navigate(attempt, "confirmation", "samples_per_side"), 3)
        phases = [(navigate(run, "phase"), navigate(run, "state")) for run in navigate_list(attempt, "runs")]
        self.assertEqual(phases, [("screening", "complete")] * 6 + [("confirmation", "complete")] * 6)

    def test_confirmation_without_fresh_runs_is_pending(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.propose(revision_b, revision_a, "--repo", str(repo))
        self.screen(1, revision_a, revision_b)
        self.assertEqual(self.register().returncode, 0)
        result = self.decide(plan="confirmation")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.result_of(result), "pending")
        self.assertEqual(self.accepted(), revision_a)

    def test_reattached_screening_runs_cannot_confirm(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.propose(revision_b, revision_a, "--repo", str(repo))
        screening = self.screen(1, revision_a, revision_b)
        self.assertEqual(self.register().returncode, 0)
        for label, path in screening:
            side = label.split("-")[0]
            again = self.record_run(1, label, side, path)
            self.assertEqual(again.returncode, 0, again.stdout)
            self.assertIn("unchanged", again.stdout)
            self.assertIn("screening", again.stdout)
        self.assertEqual(len(navigate_list(self.attempt(1), "runs")), 6)
        result = self.decide(plan="confirmation")
        self.assertEqual(self.result_of(result), "pending", result.stdout)
        self.assertEqual(self.accepted(), revision_a)

    def test_screening_execution_under_a_new_label_is_rejected(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.propose(revision_b, revision_a, "--repo", str(repo))
        screening = self.screen(1, revision_a, revision_b)
        self.assertEqual(self.register().returncode, 0)
        label, path = screening[0]
        replay = self.record_run(1, "fresh-" + label, "baseline", path)
        self.assertEqual(replay.returncode, 1, replay.stdout)
        self.assertIn("already recorded as " + label, replay.stdout)

    def test_confirmation_rejects_executions_before_registration(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.propose(revision_b, revision_a, "--repo", str(repo))
        self.screen(1, revision_a, revision_b)
        early = self.tmp / "early.json"
        write_evidence(early, 70.0, head=revision_b, run=9000, created=now_iso())
        self.assertEqual(self.register().returncode, 0)
        refused = self.record_run(1, "early", "candidate", early)
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("before confirmation was registered", refused.stdout)

    def test_confirmation_uses_the_registered_sample_count(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.propose(revision_b, revision_a, "--repo", str(repo))
        self.screen(1, revision_a, revision_b)
        self.assertEqual(self.register().returncode, 0)
        self.record_side(1, "baseline", [100.0, 101.0, 99.0], revision_a)
        self.record_side(1, "candidate", [100.0, 99.0, 101.0, 50.0, 50.0, 50.0], revision_b)
        result = self.decide(plan="confirmation")
        self.assertNotEqual(self.result_of(result), "better", result.stdout)
        self.assertEqual(self.attempt(1)["status"], "not-selected")
        self.assertEqual(self.accepted(), revision_a)

    def test_idempotent_repeat_returns_stored_decision(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        second = self.decide(plan="confirmation")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.result_of(second), "better")
        self.assertEqual(self.accepted(), revision_b)

    def test_finalized_attempt_accepts_no_runs(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        extra = self.tmp / "evidence-sneaky.json"
        write_evidence(extra, 300.0, head=revision_b, run=9001)
        refused = self.record_run(1, "sneaky-0", "candidate", extra)
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("accepted", refused.stderr)
        self.assertEqual(self.attempt(1)["status"], "accepted")

    def test_candidate_evidence_cannot_certify_another_revision(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        wrong = self.tmp / "evidence-wrong.json"
        write_evidence(wrong, 70.0, head=SHA_A, run=5)
        result = self.record_run(1, "cand-0", "candidate", wrong)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("cannot certify", result.stdout)

    def test_relabeled_provider_execution_is_one_sample(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        path = self.tmp / "evidence-base-0.json"
        write_evidence(path, 100.0, head=SHA_A, run=9)
        self.assertEqual(self.record_run(1, "base-0", "baseline", path).returncode, 0)
        for label in ("base-1", "base-2"):
            replay = self.record_run(1, label, "baseline", path)
            self.assertEqual(replay.returncode, 1, replay.stdout)
            self.assertIn("already recorded as base-0", replay.stdout)

    def test_evidence_with_relabeled_identity_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        path = self.tmp / "evidence-forged.json"
        write_evidence(path, 100.0, head=SHA_A, run=9)
        value = as_test_object(json.loads(path.read_text()), "evidence")
        as_test_object(value["provider"], "provider")["run_id"] = "999"
        path.write_text(json.dumps(value))
        result = self.record_run(1, "base-0", "baseline", path)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("does not match its receipts", result.stdout)

    def test_interval_inside_threshold_is_not_a_win(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        self.record_side(1, "baseline", [100.0, 100.0, 100.0, 102.0, 98.0], SHA_A)
        self.record_side(1, "candidate", [94.0, 94.0, 94.0, 78.0, 110.0], SHA_B)
        result = self.decide()
        report = as_test_object(json.loads(result.stdout), "decision report")
        self.assertEqual(report["result"], "inconclusive")
        detail = as_test_object(report["detail"], "decision detail")
        self.assertGreaterEqual(field_float(detail, "improvement"), field_float(detail, "threshold"))
        first = navigate_list(detail, "improvement_interval")[0]
        assert isinstance(first, (int, float))
        self.assertLess(float(first), field_float(detail, "threshold"))
        self.assertEqual(self.accepted(), SHA_A)

    def test_exact_kind_with_an_empty_side_is_invalid(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        self.record_side(1, "candidate", [70.0], SHA_B)
        result = self.cli("decide", "--record", str(self.record), "--experiment", "setup",
                          "--attempt", "1", "--kind", "exact")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("at least one complete sample", result.stdout)

    def test_refused_confirmation_writes_nothing(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        before = self.record.read_text()
        refused = self.decide(plan="confirmation")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertEqual(self.record.read_text(), before)

    def test_kind_typo_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        result = self.cli("decide", "--record", str(self.record), "--experiment", "setup",
                          "--attempt", "1", "--kind", "wall-time")
        self.assertEqual(result.returncode, 2, result.stdout)


class StaleProposalTest(CampaignTest):
    def test_stale_base_is_rejected_and_retained(self) -> None:
        repo, revision_a, revision_b, revision_c = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        stale = self.propose(revision_c, revision_a, "--repo", str(repo), "--hypothesis", "improve y")
        self.assertEqual(stale.returncode, 1, stale.stdout)
        self.assertIn("is not the accepted revision", stale.stderr)
        rejected = self.attempt(2)
        self.assertEqual(rejected["status"], "rejected-stale")
        self.assertEqual((rejected["base_revision"], rejected["candidate_revision"]), (revision_a, revision_c))
        self.assertEqual(self.accepted(), revision_b)

    def test_rejected_lineage_cannot_be_promoted_by_later_commands(self) -> None:
        repo, revision_a, revision_b, revision_c = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        stale = self.propose(revision_c, revision_b, "--repo", str(repo))
        self.assertEqual(stale.returncode, 1, stale.stdout)
        self.assertIn("not a descendant", stale.stderr)
        self.assertEqual(navigate(self.attempt(2), "lineage"), {
            "status": "rejected", "base": revision_b, "candidate": revision_c, "repo": str(repo),
            "detail": "candidate " + revision_c + " is not a descendant of base " + revision_b + " in " + str(repo),
        })
        evidence = self.tmp / "late.json"
        for side, head in (("baseline", revision_b), ("candidate", revision_c)):
            write_evidence(evidence, 50.0, head=head, run=7000 if side == "baseline" else 7001)
            attached = self.record_run(2, side + "-late", side, evidence)
            self.assertEqual(attached.returncode, 1, attached.stdout)
            self.assertIn("rejected-stale", attached.stderr)
        for command in (self.decide(2), self.register(2), self.decide(2, plan="confirmation")):
            self.assertEqual(command.returncode, 1, command.stdout + command.stderr)
            self.assertIn("rejected-stale", command.stderr)
        self.assertEqual(self.attempt(2)["status"], "rejected-stale")
        self.assertEqual(self.attempt(2)["runs"], [])
        self.assertEqual(self.accepted(), revision_b)

    def test_rebuilt_candidate_gets_a_new_attempt(self) -> None:
        repo, revision_a, revision_b, revision_c = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        self.propose(revision_c, revision_b, "--repo", str(repo))
        rebuilt = git_merge(repo, revision_b, revision_c)
        self.accept(repo, revision_b, rebuilt, 3)
        self.assertEqual(self.attempt(2)["status"], "rejected-stale")
        self.assertEqual((repo / "vals.txt").read_text(), "50 1\n")

    def test_unresolvable_revision_stays_unverified(self) -> None:
        repo, revision_a, _, _ = self.git_campaign()
        result = self.propose("d" * 40, revision_a, "--repo", str(repo))
        self.assertEqual(result.returncode, 0, result.stderr)
        lineage = as_test_object(navigate(self.attempt(1), "lineage"), "lineage")
        self.assertEqual(lineage["status"], "unverified")
        self.assertIn("could not be checked", field_str(lineage, "detail"))
        self.assertEqual(self.attempt(1)["status"], "proposed")

    def test_rebase_flag_is_removed(self) -> None:
        self.init_campaign()
        self.add_experiment()
        result = self.propose(SHA_C, SHA_A, "--rebase")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("rebase", result.stderr)

    def test_branch_evaluates_stale_work_as_independent_family(self) -> None:
        repo, revision_a, revision_b, revision_c = self.git_campaign()
        self.accept(repo, revision_a, revision_b, 1)
        result = self.propose(revision_c, revision_a, "--repo", str(repo), "--as-branch", "setup-y")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.accepted("setup-y"), revision_a)
        self.assertEqual(navigate(self.attempt(1, "setup-y"), "lineage", "status"), "verified")
        self.assertEqual(self.accepted(), revision_b)


class RecordRunTest(CampaignTest):
    def test_reattach_does_not_duplicate(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        path = self.tmp / "evidence-base-0.json"
        write_evidence(path, 100.0, head=SHA_A, run=1)
        self.assertEqual(self.record_run(1, "base-0", "baseline", path).returncode, 0)
        second = self.record_run(1, "base-0", "baseline", path)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("unchanged", second.stdout)
        self.assertEqual(len(navigate_list(self.attempt(1), "runs")), 1)
        self.assertEqual(navigate(self.load_record(), "experiments", "setup", "budget", "spent_runs"), 1)

    def test_side_change_is_rejected(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        path = self.tmp / "evidence.json"
        write_evidence(path, 100.0, head=SHA_A, run=1)
        self.record_run(1, "base-0", "baseline", path)
        switched = self.record_run(1, "base-0", "candidate", path)
        self.assertEqual(switched.returncode, 1, switched.stdout)
        self.assertIn("side change", switched.stdout)

    def test_pending_run_is_retained_refreshed_and_kept_out_of_decisions(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        running = ProviderRun(self.tmp, "slow", SHA_A, 100.0, run=4242, gate_status="in_progress")
        pending_path = self.tmp / "pending.json"
        self.assertEqual(running.collect(pending_path).returncode, 0)
        recorded = self.record_run(1, "slow", "baseline", pending_path)
        self.assertEqual(recorded.returncode, 0, recorded.stdout)
        self.assertIn("pending", recorded.stdout)
        self.collect_side(1, "baseline", SHA_A, [100.0, 101.0])
        self.collect_side(1, "candidate", SHA_B, [70.0, 71.0, 69.0])
        context = self.cli("context", "--record", str(self.record))
        self.assertIn("slow (baseline, screening, pending) provider " + REPO + "/actions/runs/4242/attempts/1",
                      context.stdout)
        waiting = self.decide()
        self.assertEqual(self.result_of(waiting), "pending", waiting.stdout)
        self.assertEqual(self.attempt(1)["status"], "measured")
        finished = ProviderRun(self.tmp, "slow-done", SHA_A, 100.0, run=4242)
        done_path = self.tmp / "done.json"
        self.assertEqual(finished.collect(done_path).returncode, 0)
        refreshed = self.record_run(1, "slow", "baseline", done_path)
        self.assertIn("refreshed (complete, screening)", refreshed.stdout)
        changed = ProviderRun(self.tmp, "slow-changed", SHA_A, 10.0, run=4242)
        changed_path = self.tmp / "changed.json"
        self.assertEqual(changed.collect(changed_path).returncode, 0)
        refused = self.record_run(1, "slow", "baseline", changed_path)
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("fixed once settled", refused.stdout)
        decided = self.decide()
        self.assertEqual(self.result_of(decided), "better", decided.stdout)

    def test_frozen_branch_accepts_evidence_but_rejects_head_change(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                 "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B, "--frozen", "true")
        path = self.tmp / "evidence.json"
        write_evidence(path, 100.0, head=SHA_A, run=1)
        recorded = self.cli("record-run", "--record", str(self.record), "--experiment", "setup",
                            "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
                            "--evidence", str(path), "--branch", "exp/setup")
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        moved = self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                         "--name", "exp/setup", "--base", SHA_A, "--head", SHA_C)
        self.assertEqual(moved.returncode, 1, moved.stderr)
        self.assertIn("frozen", moved.stderr)
        branch = as_test_object(navigate(self.load_record(), "experiments", "setup", "branches", "exp/setup"), "branch")
        self.assertEqual(branch["head"], SHA_B)
        self.assertTrue(branch["frozen"])

    def test_freeze_preserves_pull_request_metadata(self) -> None:
        self.init_campaign()
        self.add_experiment()
        created = self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                           "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B,
                           "--pr", "41", "--repo-url", "getsentry/sentry", "--parent", "main",
                           "--stack-trunk", "main", "--stack-registered", "true")
        self.assertEqual(created.returncode, 0, created.stderr)
        expected = navigate(self.load_record(), "experiments", "setup", "branches", "exp/setup", "pull_request")
        for frozen in ("true", "false"):
            self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                     "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B, "--frozen", frozen)
            branch = navigate(self.load_record(), "experiments", "setup", "branches", "exp/setup")
            self.assertEqual(navigate(branch, "pull_request"), expected)
            self.assertEqual(navigate(branch, "frozen"), frozen == "true")
        self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                 "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B, "--pr", "42")
        self.assertEqual(navigate(self.load_record(), "experiments", "setup", "branches", "exp/setup",
                                  "pull_request", "number"), 42)
        self.assertEqual(navigate(self.load_record(), "experiments", "setup", "branches", "exp/setup",
                                  "pull_request", "stack_trunk"), "main")
        self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                 "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B, "--clear-pull-request")
        self.assertNotIn("pull_request", as_test_object(
            navigate(self.load_record(), "experiments", "setup", "branches", "exp/setup"), "branch"))

    def test_branch_move_with_open_attempt_refuses(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                 "--name", "exp/setup", "--base", SHA_A, "--head", SHA_B)
        path = self.tmp / "evidence.json"
        write_evidence(path, 100.0, head=SHA_A, run=1)
        self.cli("record-run", "--record", str(self.record), "--experiment", "setup",
                 "--attempt", "1", "--run-id", "base-0", "--side", "baseline",
                 "--evidence", str(path), "--branch", "exp/setup")
        moved = self.cli("set-branch", "--record", str(self.record), "--experiment", "setup",
                         "--name", "exp/setup", "--base", SHA_A, "--head", SHA_C)
        self.assertEqual(moved.returncode, 1, moved.stderr)
        self.assertIn("open", moved.stderr)

    def test_status_and_context_resume_brief(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        status = self.cli("status", "--record", str(self.record))
        self.assertEqual(status.returncode, 0, status.stderr)
        summary = as_test_object(json.loads(status.stdout), "status summary")
        open_attempts = navigate_list(summary, "experiments", "setup", "open_attempts")
        self.assertEqual([navigate(item, "attempt") for item in open_attempts], [1])
        self.assertEqual(navigate(open_attempts[0], "lineage"), "unverified")
        context = self.cli("context", "--record", str(self.record))
        self.assertIn("refresh pending runs", context.stdout)
        self.assertIn("attempt 1 proposed", context.stdout)

    def test_over_budget_is_flagged_not_enforced(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        record = self.load_record()
        as_test_object(navigate(record, "experiments", "setup", "budget"), "budget")["spent_runs"] = 99
        self.record.write_text(json.dumps(record))
        status = self.cli("status", "--record", str(self.record))
        self.assertTrue(navigate(as_test_object(json.loads(status.stdout), "status summary"),
                                 "experiments", "setup", "over_budget"))

    def test_schema_one_record_is_refused(self) -> None:
        self.init_campaign()
        record = self.load_record()
        record["schema"] = 1
        self.record.write_text(json.dumps(record))
        status = self.cli("status", "--record", str(self.record))
        self.assertEqual(status.returncode, 2)
        self.assertIn("schema 1", status.stderr)


class CombinationTest(CampaignTest):
    def compose(self) -> tuple[Path, str, str, str]:
        repo, revision_a, revision_b, revision_c = self.git_campaign()
        self.add_experiment(name="frontend", baseline=revision_a)
        self.accept(repo, revision_a, revision_c, 1, experiment="frontend")
        composed = git_merge(repo, revision_b, revision_c)
        self.accept(repo, revision_a, revision_b, 1)
        combined = self.cli(
            "combine", "--record", str(self.record), "--experiment", "setup",
            "--from-experiment", "setup", "--from-experiment", "frontend",
            "--base", revision_b, "--candidate-rev", composed, "--repo", str(repo),
        )
        self.assertEqual(combined.returncode, 0, combined.stderr)
        return repo, revision_b, composed, revision_c

    def resolve(self, *extra: str) -> subprocess.CompletedProcess[str]:
        return self.cli("resolve-combination", "--record", str(self.record), "--index", "0",
                        "--verdict", "selected", *extra)

    def test_unmeasured_combination_cannot_be_selected(self) -> None:
        self.compose()
        bare = self.resolve()
        self.assertEqual(bare.returncode, 1, bare.stderr)
        self.assertIn("requires --attempt", bare.stderr)
        stale = self.resolve("--attempt", "1")
        self.assertEqual(stale.returncode, 1, stale.stderr)
        self.assertIn("not the composed candidate", stale.stderr)
        combination = as_test_object(navigate_list(self.load_record(), "combinations")[0], "combination")
        self.assertEqual((combination["status"], combination["needs_remeasure"]), ("proposed", True))

    def test_confirmed_composition_is_selected(self) -> None:
        repo, base, composed, _ = self.compose()
        self.accept(repo, base, composed, 2)
        selected = self.resolve("--attempt", "2")
        self.assertEqual(selected.returncode, 0, selected.stderr)
        combination = as_test_object(navigate_list(self.load_record(), "combinations")[0], "combination")
        self.assertEqual((combination["status"], combination["needs_remeasure"]), ("selected", False))
        self.assertEqual(combination["confirmed_by"], {"experiment": "setup", "attempt": 2})

    def test_combination_with_moved_source_is_refused(self) -> None:
        repo, base, composed, revision_c = self.compose()
        self.accept(repo, base, composed, 2)
        moved = git_merge(repo, revision_c, composed)
        self.accept(repo, revision_c, moved, 2, experiment="frontend")
        refused = self.resolve("--attempt", "2")
        self.assertEqual(refused.returncode, 1, refused.stderr)
        self.assertIn("re-verify", refused.stderr)

    def test_rejected_verdict_needs_no_measurement(self) -> None:
        self.compose()
        rejected = self.cli("resolve-combination", "--record", str(self.record), "--index", "0",
                            "--verdict", "rejected", "--reason", "composition did not reproduce")
        self.assertEqual(rejected.returncode, 0, rejected.stderr)
        combination = as_test_object(navigate_list(self.load_record(), "combinations")[0], "combination")
        self.assertEqual(combination["status"], "rejected")


class FullCampaignTest(CampaignTest):
    def test_full_screening_to_confirmation_campaign(self) -> None:
        repo, revision_a, revision_b, _ = self.git_campaign()
        self.assertEqual(self.propose(revision_b, revision_a, "--repo", str(repo)).returncode, 0)
        baselines = self.collect_side(1, "baseline", revision_a, [100.0, 101.0, 99.0])
        candidates = self.collect_side(1, "candidate", revision_b, [90.0, 91.0, 89.0])
        compared = self.cli("compare", "--baseline", str(baselines[0][1]), "--candidate", str(candidates[0][1]))
        self.assertEqual(compared.returncode, 0, compared.stdout)
        self.assertEqual(self.result_of(self.decide()), "better")
        self.assertEqual(self.accepted(), revision_a)
        self.assertEqual(self.register().returncode, 0)
        self.collect_side(1, "baseline", revision_a, [102.0, 98.0, 100.0])
        self.collect_side(1, "candidate", revision_b, [92.0, 88.0, 90.0])
        confirmed = self.decide(plan="confirmation")
        self.assertEqual(self.result_of(confirmed), "better", confirmed.stdout)
        self.assertEqual(self.accepted(), revision_b)
        self.assertEqual(self.attempt(1)["status"], "accepted")
        status = self.cli("status", "--record", str(self.record))
        self.assertEqual(navigate_list(json.loads(status.stdout), "experiments", "setup", "open_attempts"), [])

    def test_relabeled_raw_dump_is_refused_by_the_collector(self) -> None:
        provider = ProviderRun(self.tmp, "once", SHA_A, 60.0, run=100)
        self.assertEqual(provider.collect(self.tmp / "first.json").returncode, 0)
        for label in ("101", "102"):
            relabeled = provider.collect(self.tmp / (label + ".json"), run_id=label)
            self.assertEqual(relabeled.returncode, 2, relabeled.stdout)
            self.assertIn("names no run", relabeled.stderr)

    def test_skipped_tests_cannot_win_against_executed_tests(self) -> None:
        self.init_campaign()
        self.add_experiment()
        self.propose(SHA_B, SHA_A)
        for wall in (100.0, 101.0, 99.0):
            self.next_run += 1
            provider = ProviderRun(self.tmp, "b%d" % self.next_run, SHA_A, wall, run=self.next_run)
            out = self.tmp / ("b%d.json" % self.next_run)
            self.assertEqual(provider.collect(out).returncode, 0)
            self.assertEqual(self.record_run(1, "b%d" % self.next_run, "baseline", out).returncode, 0)
        for wall in (30.0, 31.0, 29.0):
            self.next_run += 1
            provider = ProviderRun(self.tmp, "c%d" % self.next_run, SHA_B, wall, run=self.next_run,
                                   test_conclusion="skipped")
            out = self.tmp / ("c%d.json" % self.next_run)
            self.assertEqual(provider.collect(out).returncode, 0)
            self.assertEqual(self.record_run(1, "c%d" % self.next_run, "candidate", out).returncode, 0)
        decided = self.decide()
        self.assertEqual(self.result_of(decided), "invalid", decided.stdout)
        self.assertIn("expected work did not execute", decided.stdout)


class CIGateTest(unittest.TestCase):
    def python_clis(self) -> list[str]:
        local: list[str] = []
        for line in (ROOT / "scripts/clis.list").read_text().splitlines():
            fields = line.split()
            if len(fields) != 2 or line.startswith("#") or fields[1] != "-":
                continue
            if (ROOT / "scripts" / fields[0]).read_text().startswith("#!/usr/bin/env python3"):
                local.append("scripts/" + fields[0])
        return sorted(local)

    def test_check_workflow_discovers_every_test_module(self) -> None:
        workflow = (ROOT / ".github/workflows/check.yml").read_text()
        self.assertIn("python3 -m unittest discover -s scripts", workflow)

    def test_workflow_provisions_uv_before_uvx(self) -> None:
        workflow = (ROOT / ".github/workflows/check.yml").read_text()
        setup = re.search(r"uses: astral-sh/setup-uv@[0-9a-f]{40}", workflow)
        self.assertIsNotNone(setup)
        assert setup is not None
        self.assertLess(setup.start(), workflow.index("uvx "))

    def test_lint_gates_cover_extensionless_python_clis(self) -> None:
        clis = self.python_clis()
        self.assertIn("scripts/ci-campaign", clis)
        for gate in (ROOT / ".github/workflows/check.yml", ROOT / "scripts/verify"):
            text = gate.read_text()
            for tool in ("ty@", "ruff@"):
                lines = [line for line in text.splitlines() if "uvx " + tool in line]
                self.assertTrue(lines, str(gate) + " runs no " + tool)
                for cli in clis:
                    self.assertTrue(any(cli in line for line in lines), cli + " escapes " + tool + " in " + str(gate))


if __name__ == "__main__":
    unittest.main()
