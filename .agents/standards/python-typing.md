+++
name = "python-typing"
summary = "Provisional: Python type checking uses ty 1.0 or later with every rule at error, strict analysis, and full Ruff annotation checks; getsentry/sentry and getsentry/getsentry keep mypy."

[[trigger]]
paths = ["*.py", "*.pyi", "!*_pb2.py", "!*_pb2.pyi", "pyproject.toml", "ruff.toml", "ty.toml", "mypy.ini", ".mypy.ini", "pyrightconfig.json"]

[[trigger]]
shebang = ['^#!.*\bpython[0-9.]*\b']

[examples]
match = ["tools/sync/main.py", "stubs/x.pyi", "ty.toml", "mypy.ini", { path = "bin/tool", text = "#!/usr/bin/env python3\n" }]
skip = ["gen/api_pb2.py", "README.md", { path = "bin/run", text = "#!/bin/sh\n" }]
+++

# Python typing

This standard is provisional. It sets the maximum strictness that ty and Ruff support, starting from ty's [stricter checking](https://docs.astral.sh/ty/coming-from-mypy-or-pyright/#stricter-checking-with-ty) guidance and turning every remaining knob up. Where it conflicts with the [python standard](python.md), this standard wins: its ty baseline, its ty limits, its Ruff annotation choices, and its bans on `preview`, broad `ANN`, and enabling every ty rule. The rest of the python standard still applies.

## Exceptions

getsentry/sentry and getsentry/getsentry are exempt. Their type checking depends on mypy plugins, such as the django-stubs plugin, and ty does not support mypy plugins. Keep their mypy configuration and strictness. Do not add ty to them or remove mypy from them under this standard.

## Code

- Annotate every parameter and every return, in public and private functions, methods, and nested functions. This includes `*args`, `**kwargs`, unused parameters, `__init__`, and functions that return `None`.
- Do not write `Any`. Use `object` for a value that must be checked before use, then narrow it. At a third-party boundary that only returns `Any`, convert to a precise type once, at that boundary.
- Give every generic class its type arguments, such as `list[str]`, not `list`.
- Do not let a dynamic value flow into a declared assignment, return, or yield. Validate or narrow it first. A `cast` is not validation. ty rejects a cast between disjoint types and reports a redundant one.
- Keep decorators and base classes typed, so that a decorated function keeps its signature and a class keeps a known base.
- Mark every method that overrides a base-class method with `@override` from `typing`, including dunder methods such as `__eq__` and `__dir__`.
- Rules with known false positives, such as `division-by-zero`, `possibly-missing-attribute`, `possibly-missing-import`, and `redundant-condition-strict`, stay at `error`. First rewrite the code so that ty can prove it, for example with an explicit guard. Suppress only a false positive that you showed, with `# ty: ignore[rule]` on that line and the reason next to it.
- Do not use `# type: ignore`. With this configuration ty does not read it, and Ruff `PGH003` rejects the blanket form. Do not use a blanket `# ty: ignore`. Remove an ignore that no longer suppresses a diagnostic.
- Do not lower a rule's severity, exclude first-party paths, or add `[[tool.ty.overrides]]` that relax rules, to get a clean run.

## Adoption

Apply this when you bring a whole repository up to this standard with `/standardize`. The configuration below was checked with ty 1.0.0 and Ruff 0.17.6 on 2026-12-01. Use the latest published ty release that is 1.0.0 or later, and pin it exactly through the project's existing mechanism.

### ty

```toml
[tool.ty.environment]
python-version = "3.13"

[tool.ty.analysis]
return-type-inference = "always"
strict-equality-semantics = true
strict-generic-narrowing = true
respect-type-ignore-comments = false

[tool.ty.rules]
all = "error"

[tool.ty.terminal]
error-on-warning = true
output-format = "concise"
```

`all = "error"` also turns on rules that later ty releases add. Read the new diagnostics when you upgrade ty, and fix them. Do not pin an old ty release to avoid them. Set `python-version` to the project's declared minimum. Point ty at the project's real dependency environment.

### Ruff

Add these settings on top of the python standard's Ruff baseline. They replace its `preview` and `flake8-annotations` values.

```toml
[tool.ruff.lint]
preview = true
extend-select = ["ANN", "PYI", "PGH003"]

[tool.ruff.lint.flake8-annotations]
suppress-dummy-args = false
suppress-none-returning = false
mypy-init-return = false
allow-star-arg-any = false
```

`preview` makes `PYI033` check `.py` files. Put it under `lint`, not `[tool.ruff]`, so that `ruff format` keeps its stable style in repos that use it. The python standard's explicit `select` keeps preview from adding style and import-order rules. With a broad selection such as `ALL`, also set `explicit-preview-rules = true` so that preview adds no preview-only rules.

### Migrate

1. Read the current checker configuration, its CI commands, and its suppressions.
2. Add the ty and Ruff settings to the project's existing configuration files. Do not make a second, competing configuration.
3. Run the pinned `ty check` and `ruff check` on all first-party code, including tests and scripts. Fix the causes.
4. Convert each mypy or Pyright suppression that is still necessary to `# ty: ignore[rule]` with its reason. Delete the others.
5. Remove mypy, Pyright, their plugins, and their configuration after ty covers the same paths. Make the CI type check run the pinned `ty check`.

### Verify

- Run the pinned `ty check` and `ruff check` on the final tree. Both exit 0, with no warnings.
- Add a probe file with `def probe(x, y: Any) -> int: return y`. Confirm that `ruff check` fails on `x` and `Any`, and that `ty check` fails on the return. Then delete the file.
- Report the ty and Ruff versions, each suppression with its reason, and each path that the checks do not cover.
