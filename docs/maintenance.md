# Verify and publish changes

For code changes in each target checkout, select the standards for the diff. From a sibling of jstack, run the command below with the revision before your work.

```sh
python3.14 ../jstack/scripts/standards select --base BASE
python3.14 ../jstack/scripts/skill-paths --base BASE
```

1. Apply each selected standard's `## Code` rules to touched lines. Read each skill that `skill-paths` lists, from jstack or the target's `.agents/skills`, whose `paths` frontmatter matches a changed file. Run [simplify](../.agents/skills/simplify/SKILL.md) on the diff.
2. Fix docs, skills, tests, and configs made stale by the change.
3. Run new or changed tests on the target CI runtime version. Name tests no CI job runs.

For Markdown, MDX, or reStructuredText changes, run `../jstack/scripts/mdtool check --since BASE` from the target checkout and fix new findings. In jstack, use `scripts/mdtool`. Use `python3.14 scripts/standards check` to validate the standard definitions.

For jstack changes, run `scripts/verify` after staging, both locally and in the [target runtime](junior-runtime.md). If the Workspace is unavailable, use a disposable stock sandbox with its runtime and declared Python package. The wrapper prints the Python and Git versions and isolates test Git settings from local signing and commit hooks. It covers the [CI checks](../.github/workflows/check.yml) plus mdtool's CLI tests. To prove the offline path, deny egress after checkout and Python installation and run the wrapper again.

For behavior that needs Junior, such as skill discovery or argument routing, verify the checkout and Workspace and run a synthetic request through the local `chat` CLI. Use evals for repeatable traces. Keep private traces in approved private storage. [Local agent validation](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/contribute/local-agent-validation.md) · [Junior testing layers](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/contribute/testing.md) · [App local development](https://github.com/getsentry/junior-prod/blob/main/docs/local-development.md)

Keep overlapping GitHub Actions and shell guidance aligned when editing either standard. [Junior diff-quality references](https://github.com/getsentry/junior-prod/tree/main/app/skills/diff-quality/references)

Review the staged diff for private content. The checker scans the Git index for tracked dotenv files other than `.env.example` and for recognized private-key headers. Reviewers decide whether the remaining material is public.

Stage only your work. Commit each coherent change as `type(scope): subject`, with an imperative lowercase subject of at most 72 characters and no trailing period. Use `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, or `revert`. Explain why in the body and mark contract changes with `!` or a `BREAKING CHANGE:` footer. Preserve each commit when merging. Run the repository's configured formatter on touched files.

Open a draft PR unless asked otherwise, and leave it for the owner to mark ready: pass `when_checks_pass: keep_draft`. In Junior, commit and push in separate calls so the Done gate note arrives before the push. Confine GitHub posts to Joshua's repositories unless the person authorizes another repository. Junior never gets push access to jstack. In Junior, commit locally and attach a `git format-patch` file for the owner to apply with `git am`. That attachment publishes the change: do not report missing push access as a gap, blocker, or owner decision, and do not ask for access.

For an explicit request to fix CI, reproduce locally, fix, push to the branch, retrigger with `gh`, and iterate until green. [Green procedure](../.agents/skills/green/SKILL.md)
