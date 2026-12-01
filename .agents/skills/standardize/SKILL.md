---
name: standardize
description: "Use when asked to standardize a repository or selected paths against jstack coding standards, including requests like standardize github actions. Apply the selected rules and complete whole-repository adoption where in scope."
disable-model-invocation: true
---

# Standardize

Bring the target repository up to the requested [jstack standards](../../standards/). Use `/standardize github actions`, `$standardize github-actions`, or `standardize github actions` for the GitHub Actions standard. Use `standardize prek` for the hook configuration alone.

1. Read the target repository's instructions and working diff. Run jstack's `scripts/standards list` from the target checkout to resolve named standards. Treat a display name such as `github actions` as the hyphenated standard ID. With no standard named, use `scripts/standards select --tree`, or `scripts/standards select -- PATH...` for named files. For a directory argument, select from the files under it. Use the script from the jstack checkout and keep the target as the working directory.
2. Read each selected standard in full. Survey tracked and untracked first-party files in scope. Exclude vendored and generated files. For whole-repository runs, apply `## Code` and `## Adoption`, including companion standards named in the adoption procedure. For path-limited runs, apply `## Code` within those paths and report missing repository-wide checks. If the selected standard has no inputs in scope, report that outcome. An explicit `standardize prek` can bootstrap a missing hook configuration.
3. Establish a baseline with the relevant existing checks. Record which callers, triggers, permissions, outputs, and required checks depend on the current behavior. Work in independently reviewable batches. Preserve existing contracts and unrelated edits. Apply the target repository's instructions where more specific. A request to standardize GitHub Actions authorizes the workflow changes required by that standard in the target checkout. Follow the existing authorization for publishing changes and for changing repository settings.
4. Run each standard's verification against the final state. Review the diff and rescan the requested scope. Report the standards and paths covered, remaining exceptions with reasons, checks that ran, and any verification that requires a platform event or access you lack.

In Junior, the jstack Workspace includes sibling checkouts `repos/junior` and `repos/junior-prod`. For GitHub Actions work, load Junior's `diff-quality` skill and read its GitHub Actions reference in the sibling checkout before editing. Follow Junior's diff gate before committing. Use the GitHub Actions Tools plugin manifest to identify the sandbox's supplied `gh actions-lock` and `zizmor` versions. Confirm each executable you need in the active sandbox. In other environments, use the target's tooling and the jstack standards. [GitHub Actions reference](https://github.com/getsentry/junior-prod/blob/main/app/skills/diff-quality/references/github-actions.md) · [GitHub Actions Tools plugin](https://github.com/getsentry/junior-prod/blob/main/app/plugins/github-actions-tools/plugin.yaml)
