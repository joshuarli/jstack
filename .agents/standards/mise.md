+++
name = "mise"
summary = "Provisional: a repository's development environment is one mise.toml with exact tool pins, a committed mise.lock, and a setup task; a repository that used devenv keeps devenv sync as its setup command, with a compatibility devenv/sync.py for older devenv releases; every documented command works without shell activation, and direnv goes."

[[trigger]]
paths = ["mise.toml", "mise.lock", ".mise.toml", "mise/config.toml", ".mise/config.toml", ".config/mise.toml", ".config/mise/config.toml", "mise-tasks/", ".mise/tasks/", ".envrc", ".tool-versions", "devenv/config.ini", ".devenv/config.ini", ".devenv/sync.py", "Brewfile"]

[examples]
match = ["mise.toml", "mise.lock", ".envrc", "devenv/config.ini", ".devenv/sync.py", "services/api/.envrc", "mise-tasks/setup"]
skip = ["docs/mise.md", "mise.local.toml", "mise.toml.example", "src/devenv.py", "devenv/sync.py"]
+++

# mise

This standard is provisional. It moves one repository at a time from [devenv](https://github.com/getsentry/devenv) setup scripts and direnv to [mise](https://mise.jdx.dev/). A repository used devenv when it has a repo config directory, `devenv/config.ini` or `.devenv/config.ini`. In such a repository, `devenv sync` stays the setup command people run. A repository without one gets no devenv files.

The goal is that the environment is built when a command runs, not by earlier shell state. Shell activation, such as `mise activate`, stays an optional convenience. Scripts, CI, IDEs, and coding agents get the same environment without it.

## Code

### One config, exact pins

- Keep one `mise.toml` at the repository root. Do not add `.tool-versions`, a second project config, or per-tool version files for tools that mise installs.
- A `mise.toml` that the repository ships to another environment, such as the tool list of a sandbox image, is an artifact, not the project config. Keep it in a directory named for that role with its own `mise.lock`, and leave it out of this standard. Check that `mise lock` in that directory does not pick up the root pins.
- Pin every tool to an exact version, such as `terraform = "1.3.9"`. Do not use `latest`, a major-only version, or a range in `mise.toml`.
- A version file that CI or a Dockerfile already reads, such as `.node-version` or `packageManager` in `package.json`, stays the only pin for that tool. List the tool in `[settings] idiomatic_version_file_enable_tools` and say which consumers read the file in a comment. Do not pin the same tool in `mise.toml` too.
- uv owns Python and the Python tools in `uv.lock`, such as ruff, ty, and prek. Pin `uv` in `mise.toml`, not `python`. pnpm or npm owns JavaScript packages.
- Set `min_version` to the oldest mise release that the config needs. Set `[settings] minimum_release_age = "7d"`, so that `mise upgrade` and `mise lock --bump` skip releases younger than a week. Pick new pins by the same rule, with `mise latest --minimum-release-age 7d <tool>`.
- Prefer `aqua:` and core backends, which record a URL and checksum per platform. Use a `vfox:` or `asdf:` backend only when the registry has nothing else, and check that `mise.lock` records a checksum for it.

### Lockfile

- Commit `mise.lock`. Generate it with `mise lock --platform` for every platform that runs the tools, usually `linux-x64,macos-arm64,macos-x64`. Commit `.mise/locks/` too when mise creates it.
- Change a pin and its lock entry in the same commit. `mise lock --check` passes before you commit.
- Review a lock diff like a dependency bump. A changed checksum for an unchanged version is a finding. Do not delete entries or checksums to get past a mismatch.

### Environment

- `[env]` holds only non-secret local defaults, such as the address of a local database container. Load secrets from a gitignored `.env` with `_.file = ".env"`. Put `_.file` first, so that explicit values override it, as direnv's `dotenv` followed by `export` did.
- Put repository script directories on `PATH` with `_.path = ["{{config_root}}/<dir>"]`. Do not add `.venv/bin`. Run Python tools with `uv run`.
- Gitignore `.env`, `mise.local.toml`, and `mise.local.lock`.

### Entry points

- Define one `setup` task in `mise.toml`. It replaces the old setup, such as `sync.py`: it installs dependencies, such as `uv sync --frozen` or `pnpm install --frozen-lockfile`, creates local files from their templates, and installs Git hooks if the old setup did. Port the steps the old setup ran; do not add new ones. `mise run` installs missing tools first, so the task does not call `mise install`. devenv releases after 1.40.0 find `mise.toml`, install mise when it is missing, and run `mise install` and this task on `devenv sync` and `devenv fetch`.
- In a repository that used devenv, document `devenv sync` as the setup command. Where mise is installed, `mise run setup` does the same without devenv. In a repository that did not, document `mise run setup`.
- In a repository that used devenv, keep a compatibility `devenv/` directory for devenv 1.40.0 and older, which ignore `mise.toml` and run `sync.py`. Copy [`examples/mise/devenv/`](https://github.com/getsentry/devenv/tree/main/examples/mise/devenv) from getsentry/devenv unchanged: an empty `config.ini` and a standard-library `sync.py` that finds or installs mise, then runs `mise install` and `mise run setup`. Do not set `minimum_version`, and do not add other steps to that `sync.py`. When a repository linter or coverage threshold rejects the file, exclude it there, such as with coverage `omit`, instead of editing it. Newer devenv releases skip it. Do not add the directory to a repository that did not use devenv. In getsentry/devenv itself, `devenv/` is the package, so it has no compatibility directory.
- Keep a task's `run` to a list of single commands. Logic that needs more, such as a loop or a condition beyond `test ... || ...`, goes in a file task under `mise-tasks/` and follows the [shell standard](shell.md).
- Every documented command runs without activation. Use `mise run <task>`, `mise exec -- <command>`, `uv run`, `pnpm run`, or a make target that calls one of them. A make target that needs a pinned tool or a `_.path` script calls it through `mise exec --`. A doc with many commands can say once, before them, that they need `mise exec --` without activation, instead of prefixing each one.
- Do not tell people to run `mise trust`. `mise run`, `mise exec`, and `mise install` trust the project config on use. Do not set `paranoid` in the project config.
- Replace the old repo config directory with the compatibility directory: delete the other files in `devenv/`, and `.devenv/config.ini` and `.devenv/sync.py`, because a devenv release reads `.devenv/` first when it has a `config.ini`. Delete `.envrc` files and `Brewfile` entries for tools that mise installs, and remove their exclusions from linters and test runners.

### CI

- When CI needs a tool that `mise.toml` pins, install it with a commit-pinned [`jdx/mise-action`](https://github.com/jdx/mise-action). Pin mise with its `version` input to a release at least seven days old, and limit the install with `install_args`. The action installs from `mise.lock` with `--locked`. Remove the per-tool setup actions, version files, and download steps that it replaces.
- Set `cache: false` on the action in a job that builds release artifacts or pushes to the repository. zizmor reports its default cache there as cache poisoning.
- A job that tests installing tools on a machine without mise, such as a bootstrap test, keeps its own tool setup, because the action puts mise on `PATH`. Name that exception and its duplicated pin in the change description.
- CI that reads an idiomatic version file, such as `setup-node` with `node-version-file`, can stay as it is.

## Adoption

Apply this when you move a whole repository to mise with `/standardize mise`.

1. Inventory what the current setup does: the repo config directory's `sync.py` and `config.ini`, every `.envrc`, the `Brewfile`, version files such as `.terraform-version`, and every CI step and doc that reads them. Record each tool, its version, and each environment variable and `PATH` entry.
2. Write `mise.toml`. Keep current versions of tools that CI or production depends on, such as Terraform. Pin unpinned tools, such as Brewfile entries, to the newest release that is at least seven days old. Move each `sync.py` step to the `setup` task or delete it with a reason. Move `.envrc` variables to `[env]`, except secrets.
3. Run `mise lock --platform linux-x64,macos-arm64,macos-x64` and `mise lock --check`. Run `mise install --locked` and call each tool through `mise exec --` to check its version.
4. If the repository used devenv, replace the repo config directory with the compatibility directory. Delete the `.envrc` files, the `Brewfile`, and the replaced version files. Update CI under the [GitHub Actions standard](github-actions.md). Update the agent instructions, README, and docs that name `direnv allow`, `make setup`, or a deleted file, and name the setup command. Gitignore the local files.
5. Run the repository's tests and hooks through the new entry points, such as `mise exec -- uv run prek run --all-files`. Run `mise run setup`, and `devenv sync` if the repository used devenv, where their steps can run, and name any step that needs an interactive login or other access.
6. In the change description, give the migration for existing checkouts: run the setup command, run `direnv revoke` in each directory that had an `.envrc`, and prefix commands that used the old shell environment with `mise exec --`. Name anything mise does not install, such as a desktop app.

## Verify

- `mise lock --check` passes, and `mise install --locked` succeeds from an empty data directory where the network allows it.
- Each documented command works in a shell without `mise activate` and without direnv.
- In a repository that used devenv, `devenv sync` runs the setup task, both from a devenv release after 1.40.0 and from devenv 1.40.0, which runs the compatibility `sync.py`.
- In a repository that used devenv, `devenv/sync.py` and `devenv/config.ini` match `examples/mise/devenv/` in getsentry/devenv. A repository that did not has no `devenv/` directory.
- No tracked file names `direnv allow`, `make setup`, or a deleted version file.
