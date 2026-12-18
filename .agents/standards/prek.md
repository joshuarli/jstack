+++
name = "prek"
summary = "Use one active, pinned prek configuration per project and preserve hook behavior across local and CI runs."

[[trigger]]
paths = ["prek.toml", ".pre-commit-config.yaml", ".pre-commit-config.yml", ".prekignore"]

[examples]
match = ["prek.toml", ".pre-commit-config.yaml", "packages/web/.pre-commit-config.yml"]
skip = ["docs/prek.md", ".pre-commit-hooks.yaml", "prek.toml.example"]
+++

# prek

## Code

- Keep one active [configuration](https://prek.j178.dev/configuration/) per project. Extend the existing `prek.toml` or `.pre-commit-config.yaml` file in place. Use `.pre-commit-config.yaml` for new projects that share configuration with pre-commit. Preserve separate workspace configs where each serves a distinct project.
- Pin remote hook repositories to exact releases or immutable commits. Keep language hooks aligned with the repository's toolchain. Set stages, file filters, and exclusions to the checks they own.
- Run each local hook's tool from the project's lock, with the command CI runs, such as `entry: uv run --locked ruff check --fix`. Never resolve a hook's tool through PATH, such as `entry: ruff` with `language: system`, or call it as `.venv/bin/TOOL`. A tool that the project's lockfile pins runs from that lock, not from a remote hook repository with a second pin. Run whole-project checks, such as type checkers, with `pass_filenames: false`.
- Keep existing stages, hook IDs, and coverage when migrating. Keep new CI checks read-only and independent of secrets. Gate write-back workflows separately under the repository's event and credential policy.
- Validate the config with `prek validate-config PATH`. Run new or changed hooks against meaningful inputs and confirm they execute. Run mutating hooks only on a disposable checkout when verifying a change that has to preserve the working tree.

## Opt-out

A repository opts out of prek when its agent instructions, such as `AGENTS.md`, say so, or when a maintainer declines hooks for it. Record a maintainer's opt-out in the target's agent instructions in the same change, so later runs keep it. In an opted-out repository:

- Do not add a hook configuration, a hook CI job, or contributor hook setup. Keep an existing configuration unless the maintainer asks to remove it.
- Run the adoption baseline's schema checks as pinned, read-only CI steps, such as `check-jsonschema --builtin-schema vendor.github-workflows` on workflows and `vendor.github-actions` on action manifests. The zizmor CI job covers the audit.
- State the opt-out and its source in the change description.

## Adoption

Use this baseline when the repository has no equivalent checks. Merge the hooks into the active config and reuse equivalent checks. The ordinary commit stage gets check-only hygiene. Add language-specific checks when the target has those languages and a documented policy. For POSIX shell, use the [shell standard](shell.md).

```yaml
default_stages: [pre-commit]
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-case-conflict
      - id: check-executables-have-shebangs
      - id: check-merge-conflict
      - id: check-symlinks
      - id: check-yaml
```

Add these hooks when adopting the [GitHub Actions standard](github-actions.md). Append the entries under `repos` or express the same entries in the target's `prek.toml`. Verify the selected releases and keep the zizmor pin aligned with CI. The offline hook checks selected YAML inputs. Run a separate full-tree audit when changing zizmor configuration, and keep that audit in CI.

```yaml
  - repo: https://github.com/python-jsonschema/check-jsonschema
    rev: 0.38.2
    hooks:
      - id: check-github-actions
      - id: check-github-workflows
  - repo: https://github.com/zizmorcore/zizmor-pre-commit
    rev: v1.32.0
    hooks:
      - id: zizmor
        args: [--no-progress, --offline]
```

1. Trace existing pre-commit or prek invocations through contributor setup and CI. If adding `default_stages`, preserve the effective stages of existing hooks. Update those entry points to use a pinned prek where appropriate. Keep upstream pre-commit compatibility if existing callers require it. If the repo has no hook job, wire the hooks into CI only when the requested adoption includes CI changes.
2. Check the active runtime for `prek`. Use the target's pinned installation or a verified task-local release when the runtime lacks it. Junior's GitHub Actions Tools plugin supplies `zizmor` and `gh actions-lock`. It does not provision `prek`. Use the supplied `zizmor` for the direct audit and report any hook validation blocked by runtime or network access.
3. Validate each changed config. Run the new hooks against representative files with `prek run --files PATH...`, or use `prek run --all-files` for a new baseline of read-only hooks. Confirm a workflow and a composite action hit their schema hooks and that zizmor collects the expected files. Report skipped inputs and checks that still need CI.
