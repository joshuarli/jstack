+++
name = "distroless"
summary = "Production container images build on a DHI -dev image from the sentryio dhi-mirror and run on the matching shell-less image as a non-root user, with exec-form commands, a build-time smoke test, and BuildKit builds; getsentry/rfcs RFC 0157 is canonical."

[[trigger]]
paths = ["Dockerfile", "Dockerfile.*", "*.Dockerfile", "Containerfile", "cloudbuild.yaml", "cloudbuild.yml", "!*.md"]

[examples]
match = ["Dockerfile", "backend/Dockerfile", "Dockerfile.distroless", "docker/app.Dockerfile", "frontend/cloudbuild.yaml"]
skip = ["docs/Dockerfile.md", "docker-compose.yml", ".dockerignore", "src/dockerfile.py"]
+++

# distroless

[RFC 0157](https://github.com/getsentry/rfcs/blob/main/text/0157-distroless-base-images.md) is canonical for these rules, and its Image conventions section states them for people. When this standard and the RFC disagree, the RFC wins. Change a rule here only together with the same change to the RFC, through a pull request to getsentry/rfcs, and update this file when the RFC changes. The RFC also lists which services have adopted it.

The rules cover Python and Node.js services. Rust and Go binaries follow the same rules on `dhi-mirror/static:<date>-glibc-debian13`.

## Code

### Base images

- Build `FROM us-docker.pkg.dev/sentryio/dhi-mirror/<python|node>:<version>-debian13-dev` and run `FROM` the same tag without `-dev`. Do not pull from `dhi.io`, which needs a login, or from Docker Hub. The mirror serves only the packages in `dhi_allowed_packages` in [`dhi_mirror.tf`](https://github.com/getsentry/ops/blob/master/terraform/sentryio/artifact-registry/dhi_mirror.tf).
- Pin the exact runtime version, such as `3.14.11` or `24.24.0`, once in an `ARG` before the first `FROM`, and use it in both stages. Keep it equal to the repository's version file, such as `.python-version` or `.node-version`, and the type checker's target. List the mirror's tags with `curl -s https://us-docker.pkg.dev/v2/sentryio/dhi-mirror/<package>/tags/list`.

### Stages

- The build stage installs dependencies, compiles, and drops development dependencies. The runtime stage only copies results with `COPY --from`.
- Python: create a virtual environment at a fixed path, such as `/.venv`, with the base image's `python3`, install from the lockfile or pinned requirements, and copy the environment. DHI Python lives in `/usr/bin`, not `/usr/local/bin`, so a venv made with another interpreter breaks in the runtime image. Put the venv's `bin` first on `PATH`.
- Node.js: install with `npm ci` or `pnpm install --frozen-lockfile`, build, run `npm prune --omit=dev --ignore-scripts` or the pnpm equivalent, and copy `node_modules` and the build output. Set `NODE_ENV=production`.
- The `-dev` image has `apt-get`. Install build-only packages, such as `git` for a Git requirement, there and nowhere else.
- Copy each shared library, font, or data file that the runtime image lacks from the build stage, and say in a comment which code needs it. Find native libraries with `ldd` on the built extension modules.
- The runtime stage is the last stage, so a build without `--target` produces it. Put test and debug targets before it, or end the file with `FROM <runtime-stage>`.

### Runtime contract

- Run as the base image's non-root user and say so with `USER`: `nonroot` (uid 65532) for Python, `node` for Node.js. Leave copied code root-owned unless the process writes to it.
- `ENTRYPOINT`, `CMD`, and every `RUN` in the runtime stage use exec form. Shell form fails there, because the image has no `/bin/sh`.
- Read configuration, such as the listen port, from the environment in the application or server, not through shell expansion. For example, Gunicorn binds `0.0.0.0:$PORT` itself when `PORT` is set and no `--bind` is given. Port shell entrypoint scripts to the application's language.
- Health checks, readiness probes, and lifecycle hooks call an application subcommand, such as `healthcheck` or `drain`, or an HTTP or gRPC endpoint. Never `sh -c`, `curl`, or `wget`, which the image does not have.
- The runtime stage runs at least one exec-form `RUN` that starts the copied environment, such as the application's CLI or `gunicorn --version`, so a broken interpreter path or missing library fails the build.

### Builds

- Build with BuildKit through `docker buildx`. Do not use the classic `docker build` of Docker before 23.0, such as `gcr.io/cloud-builders/docker:latest` (Docker 20.10.24), which cannot unpack the zstd layers of DHI images.
- In Cloud Build, run buildx from `gcr.io/cloud-builders/docker:29`: one step `buildx create --driver docker-container --driver-opt image=ghcr.io/getsentry/image-mirror-moby-buildkit:<version> --use --bootstrap`, then one step `buildx build --push`. Use the BuildKit version that getsentry/action-build-and-push-images pins. Drop a separate `docker push` step.
- Keep the zstd base layers when every consumer of the image supports zstd, such as Docker 23.0 or later, containerd 1.5 or later, and Cloud Run. Force gzip with `--output type=image,push=true,compression=gzip,force-compression=true` only for a consumer on Docker before 23.0, and name that consumer in a comment. Before you remove a forced gzip, read the change that added it, confirm that each consumer it names now supports zstd, and ask its author. getsentry's shared build actions keep it for organization relocation validation, which runs self-hosted on Cloud Build's Docker 20.10 daemon.

## Adoption

Apply this when you move a repository's images with `/standardize distroless`.

1. Inventory every Dockerfile and its consumers: build configs (`cloudbuild.yaml`, workflows, GoCD), deploy targets (Cloud Run, Kubernetes, self-hosted, devservices), probes and hooks, and anything that runs `docker exec`, `sh -c`, or a shell entrypoint against the image. Find consumers by content, not file name: search every file for builder images such as `gcr.io/cloud-builders/docker`, because some code generates its build config at runtime. Record the current base, user, entrypoint, exposed port, and environment.
2. Read the runtime's version files and pick the newest mirror tag of that version. When the version is past or near end of life, raise it in the same change, with the version file and type-checker target, after the repository's checks pass on the new version.
3. Rewrite each Dockerfile to the Code rules. Find OS dependencies the old image provided, such as `git`, fonts, CA certificates, or native libraries, and move each one to the build stage or copy it into the runtime image.
4. Port shell entrypoints, shell-form commands, and shell probes. When a contract changes, such as how the port is bound, keep the externally visible behavior and name the change in the description.
5. Move image builds to BuildKit under the Builds rules. Keep image names, tags, and deploy steps unchanged.
6. Add a pointer to RFC 0157 in the repository's agent instructions, stating that the runtime image has no shell.
7. Name in the change description every verification that waits on a platform event, such as the first Cloud Build run or deploy after merge.

## Verify

- `docker build -f <Dockerfile> .` succeeds for each image, including the runtime stage's smoke `RUN`. Use the repository's documented build context.
- `docker run --rm --entrypoint sh <image> -c true` fails with `exec: "sh": executable file not found`.
- `docker image inspect --format '{{.Config.User}}' <image>` prints a non-root user, and the process uid inside the container is not 0.
- The container starts with the production environment, such as `PORT`, listens on the expected address, and answers a request. Name any image that cannot start without credentials, and what you ran instead.
- `rg -n '^FROM' --glob '*Dockerfile*'` shows only `dhi-mirror` bases for build and runtime stages, except named build-only tools such as a pinned `uv` image.
- A build through the changed build config, such as the buildx steps run locally with `gcr.io/cloud-builders/docker:29` against a local registry, pushes an image that the deploy target can pull.
