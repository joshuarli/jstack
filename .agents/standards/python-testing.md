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

- **Clock.** When the test, a fixture, or the code under test reads the current time, freeze the clock at one fixed instant for the whole test, from setup to the last assertion. Use the repository's helper, such as `freeze_time` or `time_machine.travel`. Do not mix a fixture time built from the real clock, such as `before_now(days=1).replace(hour=10)`, with a window that the code under test measures from the real clock, such as `statsPeriod=24h`. Example: a test passed only after 15:00 UTC, so the default branch was red for 15 hours a day.
- **Calendar edges.** Build times from one captured `now` or one frozen instant. Do not assume that `now - 1 day` is on the previous calendar date at the same hour, that a day has 24 hours in local time, or that a month has 30 days. Use timezone-aware UTC datetimes unless the test is about another timezone.
- **Order.** Do not depend on the order of set iteration, dictionary order that comes from import or registration side effects, test execution order, or file system listing order. When output order is not a contract, sort it in the code that produces it. Example: a generated enum changed order when an unrelated import moved.
- **Generated files and import-time registries.** A test that compares a generated file, or reads a registry that fills at import time, must run on every change that can alter it. When the repository selects tests by coverage, add the test to its always-run list, because coverage does not record import-time work.
- **Randomness.** Seed every random source that affects an assertion, or assert on properties that hold for every value.
- **Shared state.** Each test creates and cleans up its own state: database rows, cache keys, environment variables, module globals, and patched objects. Do not rely on state that another test leaves behind.
- **External services.** Do not call live third-party hosts. Use the repository's fakes, recorded responses, or local services.
- **Waiting.** Wait for a named condition, not for a fixed `sleep`. Set up a mock before the call that uses it.
- **Not fixes.** Reruns, `flaky` marks, skips, longer timeouts, and weaker or removed assertions hide the cause. Fix the cause in the test, the fixture, or the product.

## Verify

- When a test reads the clock, run it twice with the whole run moved to another time, setup included: once just after 00:00 UTC and once late in the UTC day, such as 23:30. A test that passes at only one of them depends on the time of day.
- When you fix a nondeterministic test, show the sequence of events that made it fail. If you cannot run the test, reproduce its decision logic with the failing inputs instead, and say so.
- Search the same file and its siblings for the same pattern. Fix the copies in the same change when they are few. Otherwise name them in the PR.

## Update this standard

When you fix a Python test failure whose cause class is not under Code, add one rule for that class, with the failing case as its example. Make the same change to the [junior-prod Python testing reference](https://github.com/getsentry/junior-prod/blob/main/app/skills/diff-quality/references/python-testing.md), so that Junior applies it outside jstack. Do not add a rule for a single test that has no class.
