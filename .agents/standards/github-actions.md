+++
name = "github-actions"
summary = "GitHub Actions uses verified commit pins, least-privilege credentials, safe event boundaries, and zizmor audits."

[[trigger]]
paths = ["/.github/workflows/**", "/.github/actions/**", "/.github/dependabot.yml", "/.github/dependabot.yaml", "/.github/zizmor.yml", "/.github/zizmor.yaml", "/zizmor.yml", "/zizmor.yaml", "action.yml", "action.yaml"]

[examples]
match = [".github/workflows/ci.yml", ".github/actions/setup/action.yml", "actions/release/action.yaml", ".github/dependabot.yml", ".github/zizmor.yml"]
skip = ["docs/github-actions.md", "svc/.github/workflows/ci.yml", "prek.toml"]
+++

# GitHub Actions

Apply this to workflows, reusable workflows, actions, workflow scripts, Dependabot, and zizmor configuration. A repository's own guide wins where it is more specific.

## Code

### Where step logic goes

| Logic | Goes in |
|---|---|
| One command with literal arguments, such as `make test` or `pnpm check` | inline `run:` |
| A single GitHub operation with an existing `gh` command, such as adding a label | inline `run:` with `gh` and explicit `GH_TOKEN` |
| GitHub API control flow, such as publishing commits and updating a PR | `actions/github-script`, importing a module from the repo |
| Logic that `github-script` cannot do well, such as reading a Python tool's output | a Python 3 script on disk, standard library only |
| Anything else | not shell; pick one of the rows above |

- Prefer `actions/github-script` over Python. Use Python only when the step really needs it.
- Add no dependencies for step logic. `github-script` already provides Octokit (`github`), the event `context`, and `core`. Python imports only the standard library.
- Quote shell arguments, use `--` where the CLI supports it for positional input, and validate values that select options, paths, repositories, or refs. Move multi-command logic into a tested module or script when you change that logic.
- Shell that has to stay, such as a composite action that wraps a CLI, follows [shell](shell.md).

### Pinning

- In a repository using the `actions.lock` workflow lockfile, run `gh actions-lock` after changing `uses:` and review the resulting lockfile. Keep zizmor's `ref-pin` policy for covered references and enforce `gh actions-lock --verify` in CI. Use full SHAs for external reusable calls and other references the lockfile cannot cover. Use `--verify-local` only for offline coverage and report the provenance check separately.
- For references outside a lockfile, pin external actions and reusable workflows to full commit SHAs with the corresponding release tag in a version comment. Use the repository's pinning tool or resolve the ref in the owning repository. Peel annotated tags to their target commit. Check that existing version comments match their pins.
- Preserve the selected version when pinning. Audit the pin's provenance in the owning repository and check its approved catalog where one exists. If a fix requires an upgrade, verify caller and runner compatibility.
- For a same-repository reusable workflow, use GitHub's relative `./.github/workflows/...` syntax. For local actions, verify the syntax is supported on the target GitHub platform and resolves the intended checkout. A local action that depends on a secondary checkout, a workspace path, or a symlink can require `./` and an explained `self-repository` exception.

### `actions/github-script`

- Keep `script:` to an import and one call. Put the logic in a module next to the other workflow scripts, such as `.github/workflows/scripts/<name>.ts`, and export one function that takes `{github, context, core, ...inputs}`.
- Write the module in TypeScript when the repo's Node can strip types: Node 22.18+ or 23.6+, which `github-script` v8 and later run on. Use only erasable syntax: no `enum`, `namespace`, or constructor parameter properties, and import with the `.ts` extension. Otherwise use ESM `.js`.
- Type the Octokit calls the module uses in a local interface, so the repo needs no `@actions/github` dependency.
- Pass inputs through `env:` and read them from `process.env`. Never put `${{ }}` expressions in `script:`, because they are templated into the code before it runs, which allows injection.
- Use the supplied Octokit client inside `github-script`. To update a bot branch through Octokit, use the Git Data API with `force` limited to the bot's own branch. A job that genuinely needs Git can authenticate with its scoped token for that operation.
- Let API errors throw. Catch only the status the step expects, such as `422` from `updateRef` on a branch that does not exist yet, and rethrow everything else. Report failure with a thrown error or `core.setFailed`, and log with `core.info`.

Anti-pattern:

```yaml
- run: |
    gh auth setup-git
    git switch -C bot/update
    git commit -am "chore: update"
    git push -f origin bot/update
    PR=$(gh pr list --head bot/update --json number --jq '.[0].number // empty')
    [ -n "$PR" ] || gh pr create --head bot/update --title "chore: update" --body "..."
```

Fix (replace the tag with its SHA and a version comment):

```yaml
- uses: actions/github-script@v9.0.0
  env:
    NEW_FILE: ${{ runner.temp }}/artifact/file.json
  with:
    github-token: ${{ steps.bot.outputs.token }}
    script: |
      const {publish} = await import(`${process.env.GITHUB_WORKSPACE}/.github/workflows/scripts/publish.ts`);
      await publish({github, context, core, newFilePath: process.env.NEW_FILE});
```

### Python scripts

- Use `#!/usr/bin/env python3` and only the standard library, such as `json`, `argparse`, `subprocess`, and `urllib.request`.
- Take inputs as arguments or env vars, exit non-zero on failure, and run as one command per step.
- Do not feed Python to an interpreter inline (`python -c`, heredocs). Put it in a file.

### Tests

- Add a test next to each new or changed module. For TypeScript or JS, use `node:test` with `node:assert/strict`. For Python, use the repo's existing test runner for workflow scripts.
- Mock `github` with plain objects that record their calls. Assert on the API calls for each path: the no-op, the first run, an existing branch or PR, and invalid input.
- Check that a workflow the repo already runs picks up the test. If none does, add the test command to one, and say so in the PR.

### Least privilege

Every touched workflow and action grants least privilege. Fix a finding in the change instead of working around it.

| Rule | Requirement |
|---|---|
| Explicit permissions | Set workflow defaults to `{}` or the shared read scopes. Give jobs that need different scopes explicit permissions, including every read scope they still need |
| Checkout credentials | Set `persist-credentials: false`. Use explicit `true` only for a proven consumer of persisted Git credentials, such as a private base-ref fetch. Document the consumer and check it with the relevant credentials |
| No template injection | Pass expressions to `run:` and `script:` through `env:`. Quote shell expansions and preserve the producer's output encoding and consumer's parsing contract |
| Safe triggers | Privileged `pull_request_target`, `workflow_run`, and `issue_comment` jobs run trusted code. Trace checkouts, artifacts, caches, inputs, and reusable calls across the trust boundary |
| No secret leaks | A secret or token never reaches logs, outputs, artifacts, or untrusted steps |
| Pinned actions | Every external action or reusable workflow has a verified commit pin under the repository's pinning policy |
| Scoped app tokens | Scope `actions/create-github-app-token` to the repositories and `permission-*` inputs the consumer needs. Check the App installation grants them |
| Named secrets | Name each secret. A computed lookup such as `secrets[matrix.name]` loads every repository secret into the runner |

- Give write access only to the job that writes. Validate untrusted inputs and artifacts before a job uses them with write access. Keep secrets and persistent credentials away from untrusted code.
- Trace both caller and callee permissions for reusable workflows. Test fork and Dependabot PR behavior where applicable. Use the intended event and ref for jobs requiring secrets or writes.
- Set a seven-day default cooldown for enabled Dependabot version updates. Preserve an existing longer or more specific policy. Security-only entries with `open-pull-requests-limit: 0` can keep a narrow exception because cooldowns apply to version updates.
- Fix actionable zizmor findings. Keep exceptions at the smallest supported scope, with the audit ID, reason, and condition that makes the use safe. Use `zizmor.yml` under `.github/` for shared exceptions or inline ignores for single locations. Preserve valid existing configuration. Record changed trust boundaries and checks that require a scheduled, release, push, dispatch, or privileged event in the change description.

### Verify

- Run the module's tests with `node --test` or the repo's Python test runner.
- Run the repository's workflow linter and pin check where present. Run the relevant [prek](prek.md) hooks, or their CI steps in a repository that opts out. Review the pins and permission blocks against the running jobs and downstream consumers.
- Import the module the way `script:` does, with the same Node major version, to catch syntax that cannot be stripped.

## Adoption

Apply these during whole-repository adoption.

1. Inventory active workflows, composite actions, reusable calls, scripts, Dependabot entries, required checks, and the default branch. Establish a baseline with `zizmor --offline --strict-collection --collect all -- .` and with authenticated online audits when a suitable read token is available. Check that collection covered the expected inputs. Include first-party action manifests outside the default layout and pass the relevant files explicitly if needed.
2. Apply this standard across the inventory. Keep workflow changes independently reviewable. Preserve triggers, check names, outputs, and callers. Remove a dead workflow only after proving it has no supported consumer or functioning entry point.
3. Adopt the [prek standard](prek.md), including workflow and action schemas and the offline zizmor hook. Keep existing hook coverage intact. If the repository [opts out of prek](prek.md#opt-out), run the schema checks as CI steps instead.
4. Reuse or add a pinned zizmor job on `pull_request` and pushes to the actual default branch. Check out with `persist-credentials: false` and grant `contents: read` for checkout. Pin the scanner version to the hook's version when supported, set `strict-collection: true` and `collect: all`, and match the baseline's input coverage. Run online audits with the built-in token where it can read the referenced repositories. Report any references it cannot audit. [zizmor-action](https://github.com/zizmorcore/zizmor-action)
5. Use SARIF if code scanning is enabled and the event can upload. Grant `security-events: write` only to the upload job. Use `advanced-security: false` and `annotations: true` for a failing audit check where SARIF is unavailable. Confirm behavior on fork and Dependabot PRs without giving untrusted jobs write credentials. Keep a full-tree audit in CI even when prek checks selected paths.
6. Rerun the full audit and the workflow checks. Verify the CI modes available to the target repository. Identify the exact jobs that need later event-based verification and how to confirm each one succeeded.
