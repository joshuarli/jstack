+++
name = "node"
summary = "Provisional: a Node.js or TypeScript repository pins one exact Node.js Active LTS release in .node-version, installs with an exactly pinned pnpm from one frozen lockfile, keeps build tools out of production dependencies, type-checks every tsconfig with the strict baseline, lints and formats with oxlint and oxfmt, and runs the same package scripts in CI."

[[trigger]]
paths = [".node-version", ".nvmrc", "package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml", "package-lock.json", "yarn.lock", ".npmrc", "tsconfig*.json", ".oxlintrc.json", ".oxfmtrc.json", "jest.config.*", "vitest.config.*"]

[examples]
match = [".node-version", "package.json", "apps/web/package.json", "pnpm-workspace.yaml", "tsconfig.build.json", "yarn.lock", "jest.config.js"]
skip = ["docs/node.md", "src/app.ts", "README.md", "tools/x.py"]
+++

# node

This standard is provisional. It records what the important Node.js and TypeScript repositories in the getsentry organization already share, and picks the majority choice where they differ. A survey of 22 such repositories in December 2026 found pnpm in 16, oxlint in 10, oxfmt in 8, Vitest in 12, and `strict: true` in 11 of the 12 root or base tsconfigs it could read. Change a rule here when the organization's practice changes.

The [typescript standard](typescript.md) owns how TypeScript code is written. This standard owns the runtime, the package manager, the project files, and the checks.

## Code

### Runtime

- Applications and services run on the Node.js Active LTS line, Node.js 26 since October 2026. Use the newest release of that line that is at least seven days old.
- Pin the exact version, such as `26.15.0`, in one `.node-version` file at the repository root. It is the only pin. CI reads it with `setup-node` `node-version-file`, mise reads it as an idiomatic version file under the [mise standard](mise.md), and a Dockerfile repeats it in one `ARG` under the [distroless standard](distroless.md). Do not add `.nvmrc`, a `volta` field, or a `node-version` literal in a workflow. [Volta is unmaintained](https://github.com/volta-cli/volta#readme).
- A job that tests several Node.js majors, such as the supported range of a published library, keeps its matrix. The `.node-version` release is the default for every other job.
- `engines.node` states the supported range. An application names its line, such as `">=26"`. A published library keeps the range its consumers need.
- Keep the `@types/node` major equal to the `.node-version` major.
- Run a TypeScript script with `node file.ts`. Node.js 26 strips erasable types without a flag. Do not add `ts-node`. Keep `tsx` only for a script that needs syntax or path aliases that Node.js does not handle.

### Package manager

- Use pnpm. Pin the exact release in `packageManager`, such as `pnpm@12.6.0`. It is the only pnpm pin. `pnpm/action-setup` reads it when its `version` input is absent.
- Commit one lockfile, `pnpm-lock.yaml`. Delete `package-lock.json` and `yarn.lock`. Install with `pnpm install --frozen-lockfile` in CI, Dockerfiles, and setup tasks.
- Put pnpm settings in `pnpm-workspace.yaml`. Keep `.npmrc` only for registry and authentication settings.
- List every dependency that has an install script under `allowBuilds`, with `true` or `false` and a comment that says what the script does.
- Keep pnpm's release-age gate. Exclude only an exact version, such as `pkg@1.2.3`, or a scope the organization publishes, such as `@sentry/*`, and say why.
- In a workspace, share versions that several packages use through `catalog:`.

### Manifest

- Mark an application `"private": true`.
- Put only what the program loads at run time in `dependencies`. TypeScript, `@types/*`, linters, formatters, and test tools go in `devDependencies`, so that a production install or `pnpm prune --prod` drops them.
- Name scripts by role: `build`, `typecheck`, `lint`, `format`, and `test`, where the project has that step. CI, hooks, and docs call these scripts, not the binaries.
- A new package uses `"type": "module"`. An existing CommonJS package keeps its module format until a change that only migrates the format.

### TypeScript compiler

- Use TypeScript 7. Use TypeScript 6 only while a tool in the repository cannot run with 7, and name that tool.
- Every tsconfig sets `strict`, `noUncheckedIndexedAccess`, `noImplicitReturns`, `noFallthroughCasesInSwitch`, `noUnusedLocals`, `noUnusedParameters`, and `isolatedModules`. Add the checks that the typescript standard lists when you tighten a project.
- Use `nodenext` module resolution for code that Node.js runs and `bundler` for code that a bundler builds.
- The `typecheck` script checks every tsconfig that has files, including the tests. A build that emits from a narrower config does not replace it.

### Lint and format

- Lint with oxlint and format with oxfmt. Keep their config in `.oxlintrc.json` and `.oxfmtrc.json`. Set the `correctness` category to `error`.
- `lint` fails on a lint finding and on unformatted files. `format` writes.

### Tests

- New suites use Vitest. Migrate a Jest suite to Vitest in a change that only does that migration.

### CI

- A job that runs Node.js uses `setup-node` with `node-version-file: .node-version`, `pnpm/action-setup` without `version`, and `pnpm install --frozen-lockfile`. Follow the [GitHub Actions standard](github-actions.md) for action pins and permissions.
- CI runs the `typecheck`, `lint`, `test`, and `build` scripts that the project has.

## Adoption

Apply this when you move a whole repository with `/standardize node`.

1. Inventory every Node.js and pnpm version pin: `.node-version`, `.nvmrc`, `volta`, `engines`, `packageManager`, workflow `node-version` inputs, Dockerfile tags, `mise.toml`, `mise.lock`, and `@types/node`. Inventory the lockfiles, the tsconfigs, and the lint, format, and test tools.
2. Pick the Node.js release. For a Dockerfile, check that the [dhi-mirror](https://us-docker.pkg.dev/v2/sentryio/dhi-mirror/node/tags/list) has its `-debian13` and `-debian13-dev` tags. Change every pin in one commit, and refresh `mise.lock` with `mise lock` when the repository has one.
3. Move to pnpm with `pnpm import` from the old lockfile, so that resolved versions stay the same. Move build tools to `devDependencies`.
4. Add the missing compiler checks and fix each error under the typescript standard, without suppressions or exclusions.
5. Replace ESLint, Prettier, or Biome with oxlint and oxfmt. Keep each correctness rule that oxlint supports. Name each rule that it does not.
6. Apply the companion standards: the typescript standard's `## Code` to touched files, the mise standard when the repository has `mise.toml`, the distroless standard for each Dockerfile, and the GitHub Actions standard for each workflow edit.
7. A Jest suite stays until its own migration. Name it as an exception in the change description.

## Verify

- `pnpm install --frozen-lockfile`, `pnpm typecheck`, `pnpm lint`, `pnpm test`, and `pnpm build` pass on the pinned Node.js release.
- CI logs and each built image report the `.node-version` release, for example with `docker run --rm --entrypoint node <image> --version`.
- `rg -n 'node-version:|"volta"|\.nvmrc' .github package.json` finds no Node.js version other than `node-version-file: .node-version` and an intentional test matrix.
- `pnpm ls --prod --depth 0` lists no TypeScript, `@types/*`, lint, format, or test package.
