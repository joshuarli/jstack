# Junior Workspace runtime

The jstack Workspace contains the jstack, Junior, and production app checkouts. Use the runtime source and app plugin manifests to check what the Workspace provisions. Confirm executables in the active sandbox before relying on them.

| Surface | What jstack uses |
| --- | --- |
| Hosted sandbox | Junior selects Vercel `node24`. The stock image on 2026-12-01 ran Amazon Linux 2023 on `x86_64`, Node 24.22.3, Git 2.56.1, and Python 3.9.25 at `/usr/bin/python3`. |
| jstack Python | Use `python3.14`, declared by the production app's Headshot plugin. The stock sandbox's package installed CPython 3.14.10. The selector needs `tomllib`. Headshot uses a separate virtual environment. |
| Python tools | The Python Tools plugin supplies `uv`, `uvx`, `ruff`, and `ty`. Use `uv` to install packages for the sandbox's Python 3.14, which ships without `pip`. |
| GitHub Actions | The GitHub Actions Tools plugin supplies `gh actions-lock`, `zizmor`, and `prek`. |
| Local Docker provider | Junior builds an Amazon Linux 2023 image with Node 24 and fewer tools than the hosted app snapshot. Confirm or provision Python 3.14 before qualifying jstack. |

[Junior runtime selection](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/sandbox/snapshot/runtime.ts) · [Local runtime image](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/sandbox/docker/runtime-image.ts) · [App plugin manifests](https://github.com/getsentry/junior-prod/tree/main/app/plugins)

## Where checks run

| Requirement | Owner |
| --- | --- |
| Validate a staged public tree or CLI contract | [jstack verification](maintenance.md). |
| Prepare tools or files for a Workspace | The Workspace setup script runs after checkout during snapshot preparation. Plugin manifests declare app dependencies and postinstall steps. |
| Check an action after it runs | An app plugin can use `afterToolExecute` to check the active Workspace and add guidance. |
| Run the Done gate after a commit | The production app's `jstack-gate` plugin runs `standards select` and `skill-paths` after a new commit in the jstack Workspace and adds a note with the matches. The note does not replace the gate in [maintenance](maintenance.md). |
| Block or redirect a tool call | An app plugin can use `beforeToolExecute`. Scope it to the Workspace, tool, and destination. Test allow, deny, and irrelevant-Workspace paths in the app. Retain Git index and publication checks. |

[Workspace snapshot setup](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/operate/sandbox-snapshots.md) · [Plugin runtime hooks](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/extend/build-a-plugin.md#runtime-hooks) · [jstack-gate plugin](https://github.com/getsentry/junior-prod/blob/main/app/jstack-gate/plugin.ts)
