+++
name = "mise"
summary = "Provisional: a repository's development environment is one mise.toml with exact tool pins, a committed mise.lock, a setup task, and a make setup target that installs mise; every documented command works without shell activation, so devenv and direnv go."

[[trigger]]
paths = ["mise.toml", "mise.lock", ".mise.toml", "mise/config.toml", ".mise/config.toml", ".config/mise.toml", ".config/mise/config.toml", "mise-tasks/", ".mise/tasks/", ".envrc", ".tool-versions", "devenv/config.ini", ".devenv/config.ini", ".devenv/sync.py", "Brewfile"]

[examples]
match = ["mise.toml", "mise.lock", ".envrc", "devenv/config.ini", ".devenv/sync.py", "services/api/.envrc", "mise-tasks/setup"]
skip = ["docs/mise.md", "mise.local.toml", "mise.toml.example", "src/devenv.py", "devenv/sync.py"]
+++

# mise

This standard is provisional. It replaces [devenv](https://github.com/getsentry/devenv) and direnv with [mise](https://mise.jdx.dev/) in one repository at a time.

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

- Define one `setup` task in `mise.toml`. It replaces `devenv sync`: it installs dependencies, such as `uv sync --frozen` or `pnpm install --frozen-lockfile`, creates local files from their templates, and installs Git hooks if the old setup did. Port the steps the old setup ran; do not add new ones. `mise run` installs missing tools first, so the task does not call `mise install`. `devenv sync` runs this task in a repository without `sync.py`, so muscle memory keeps working during the move.
- Add a `setup` target to the root `Makefile`, and create the `Makefile` if the repository has none. `make setup` is the one documented setup command, because `make` is on a new macOS or Linux machine before mise is. When mise is not on `PATH`, the target installs it with Homebrew on macOS, or exits with the install link otherwise. Then it runs `mise run setup`. List it in the `help` target when the `Makefile` has one, and add it to `.PHONY`.

  ```make
  setup:
  	@if ! command -v mise >/dev/null 2>&1; then \
  		if [ "$$(uname -s)" = Darwin ] && command -v brew >/dev/null 2>&1; then \
  			brew install mise || exit 1; \
  		else \
  			printf '%s\n' "error: mise not found" "install it with 'brew install mise' on macOS, or see https://mise.jdx.dev/installing-mise.html, then re-run 'make setup'" >&2; \
  			exit 1; \
  		fi; \
  	fi; \
  	mise run setup
  ```

- Keep a task's `run` to a list of single commands. Logic that needs more, such as a loop or a condition beyond `test ... || ...`, goes in a file task under `mise-tasks/` and follows the [shell standard](shell.md).
- Every documented command runs without activation. Use `mise run <task>`, `mise exec -- <command>`, `uv run`, `pnpm run`, or a make target that calls one of them. A make target that needs a pinned tool or a `_.path` script calls it through `mise exec --`. A doc with many commands can say once, before them, that they need `mise exec --` without activation, instead of prefixing each one.
- Do not tell people to run `mise trust`. `mise run`, `mise exec`, and `mise install` trust the project config on use. Do not set `paranoid` in the project config.
- Do not keep devenv as a wrapper. Delete the repo config directory (`devenv/` or `.devenv/`, the one with `config.ini`), `.envrc` files, and `Brewfile` entries for tools that mise installs, and remove their exclusions from linters and test runners. In getsentry/devenv itself, `devenv/` is the package: keep it.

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
4. Add the `make setup` target. Delete the repo config directory, the `.envrc` files, the `Brewfile`, and the replaced version files. Update CI under the [GitHub Actions standard](github-actions.md). Update the agent instructions, README, and docs that name `devenv sync`, `direnv allow`, or a deleted file. Gitignore the local files.
5. Run the repository's tests and hooks through the new entry points, such as `mise exec -- uv run prek run --all-files`. Run `make setup` where its steps can run, and name any step that needs an interactive login or other access.
6. In the change description, give the migration for existing checkouts: run `make setup`, run `direnv revoke` in each directory that had an `.envrc`, and prefix commands that used the old shell environment with `mise exec --`. Name anything mise does not install, such as a desktop app.

## Verify

- `mise lock --check` passes, and `mise install --locked` succeeds from an empty data directory where the network allows it.
- Each documented command works in a shell without `mise activate` and without direnv.
- `make setup` with mise off `PATH` exits with the install message on Linux, and installs mise with Homebrew on macOS where Homebrew is present.
- No tracked file names `devenv sync`, `direnv allow`, or a deleted version file.
