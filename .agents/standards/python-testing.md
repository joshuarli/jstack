+++
name = "python-testing"
summary = "Python tests give the same result at any time, in any order, and on any machine; a fix for a nondeterministic test removes the cause, and a new cause class becomes a rule here."

[[trigger]]
paths = ["test_*.py", "*_test.py", "conftest.py", "**/tests/**/*.py", "**/testutils/**/*.py"]

[examples]
match = ["tests/sentry/api/test_x.py", "pkg/x_test.py", "conftest.py", "tests/helpers/factories.py", "src/sentry/testutils/helpers/datetime.py"]
skip = ["src/sentry/api/x.py", "tests/fixtures/data.json", "docs/testing.md"]
+++

# Python testing

A test that passes or fails because of the time of day, the test order, or the machine blocks every change behind it. The rules below name the causes that broke real default branches. The [python standard](python.md) still applies to test code.

## Code

Examples cite getsentry/sentry pull requests as `sentry#N`.

- **Clock.** When the test, a fixture, or the code under test reads the current time, freeze the clock at one fixed instant for the whole test, from setup to the last assertion. Use the repository's helper, such as `freeze_time` or `time_machine.travel`. Do not mix a fixture time built from the real clock with a window that the code under test measures from the real clock. Example: sentry#133154 passed only after 15:00 UTC, so the default branch was red for 15 hours a day.
- **Time bases.** Take one base time and offset each row from it. Do not call `before_now()` or `now()` once per row, because the calls drift apart (sentry#129937). Compare whole-second timestamps with a 1-second bound and float times with an absolute tolerance, such as `pytest.approx(x, abs=1e-6)` (sentry#131280, sentry#131277).
- **Calendar edges.** Do not assume that `now - 1 day` is on the previous calendar date at the same hour, that a day has 24 hours in local time, or that a month has 30 days. Do not put a fixture at a fixed time of day, such as today at 00:01, which is in the future just after midnight (sentry#127341). A window that rounds to day boundaries changes shape across midnight (sentry#127333). Use timezone-aware UTC datetimes unless the test is about another timezone.
- **Retention.** Keep fixture data inside the retention of the store that holds it. A fixed date ages out, and the store deletes the row at insert or at its next TTL merge. Build times relative to now or the frozen instant, and set a retention that covers the row's age (sentry#127951, sentry#127952).
- **Order.** Do not depend on set iteration, dictionary order from import or registration side effects, test execution order, or file system listing order. A query with no explicit order, such as an unordered `.first()` or `.all()[0]`, and every paginated query need an order (sentry#128264, sentry#127827). When output order is not a contract, sort it in the code that produces it.
- **Generated files and import-time registries.** A test that compares a generated file, or reads a registry that fills at import time, must run on every change that can alter it. When the repository selects tests by coverage, add the test to its always-run list, because coverage does not record import-time work.
- **Collection.** Give each test directory an `__init__.py`, so that two directories cannot import as the same module name when one process collects both (sentry#130061).
- **Randomness.** Seed or patch every random source that affects an assertion, jitter included, or assert on properties that hold for every value (sentry#128264).
- **Shared state.** Each test creates and cleans up its own state. These leaks recur:
  - Settings and options changed without the override helper, registered without cleanup, or kept in a process cache after rollback (sentry#128459, sentry#128460, sentry#129311).
  - Context variables set without a reset (sentry#129727, sentry#131953).
  - A patch on a global name, such as `time.sleep`, instead of the name in the module under test, or a patch on a lazy proxy object (sentry#128264, sentry#132017).
  - Data in a store that the test does not reset, such as Snuba or Redis, where another test can reuse the same IDs (sentry#128264, sentry#128317). Reset the store, and clear only the worker's own namespace: `flushdb`, not `flushall`.
- **Concurrency.** When a test starts a thread, a live server, or a background worker, do not let it race the test thread for state. Do not share mutable class attributes on a `threading.local` subclass (sentry#131281, sentry#131276, sentry#131740).
- **Resources.** Close every response, file, and connection that the test opens. A leak fails whichever test runs when the object is collected (sentry#127952).
- **External services.** Do not call live third-party hosts. Use the repository's fakes, recorded responses, or local services (sentry#127945, sentry#127946, sentry#127947).
- **Waiting.** Wait for a named condition, not for a fixed `sleep`. In browser tests, wait until an element is displayed and enabled, not only present (sentry#131279, sentry#129542). Do not catch an assertion and wait for a timeout instead (sentry#131170). Set up a mock before the call that uses it.
- **Not fixes.** Reruns, `flaky` marks, skips, longer timeouts, and weaker or removed assertions hide the cause. Fix the cause in the test, the fixture, or the product. Example: sentry#128457 skipped a test, and sentry#128459 later fixed the option leak that broke it.

## Verify

- When a test reads the clock, run it twice with the whole run moved to another time, setup included: once just after 00:00 UTC and once late in the UTC day, such as 23:30. A test that passes at only one of them depends on the time of day.
- When you fix a nondeterministic test, show the sequence of events that made it fail. If you cannot run the test, reproduce its decision logic with the failing inputs instead, and say so.
- Search the same file and its siblings for the same pattern. Fix the copies in the same change when they are few. Otherwise name them in the PR.

## Update this standard

When you fix a Python test failure whose cause class is not under Code, add one rule for that class, with the failing case as its example. Make the same change to the [junior-prod Python testing reference](https://github.com/getsentry/junior-prod/blob/main/app/skills/diff-quality/references/python-testing.md), so that Junior applies it outside jstack. Do not add a rule for a single test that has no class.
