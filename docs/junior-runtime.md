# Junior Workspace runtime

The jstack Workspace contains the jstack, Junior, and production app checkouts. Use the runtime source and app plugin manifests to check what the Workspace provisions. Confirm executables in the active sandbox before relying on them.

| Surface | What jstack uses |
| --- | --- |
| Hosted sandbox | Junior selects the Vercel `node:24` container image (Ubuntu 26.04). The image ships no Python; plugins declare the system packages they need. |
| jstack Python | Use `python3.14`, declared as a system package by the production app's Headshot and Python Tools plugins. The selector needs `tomllib`. Headshot uses a separate virtual environment. |
| Python tools | The Python Tools plugin supplies `uv`, `uvx`, `ruff`, and `ty`. Use `uv` to install packages for the sandbox's Python 3.14, which ships without `pip`. |
| GitHub Actions | The GitHub Actions Tools plugin supplies `gh actions-lock`, `zizmor`, and `prek`. |
| Local Docker provider | Junior builds an Ubuntu 26.04 image with the official Node 24.24.0 build and fewer tools than the hosted app snapshot. Confirm or provision Python 3.14 before qualifying jstack. |

[Junior runtime selection](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/sandbox/snapshot/runtime.ts) · [Local runtime image](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/sandbox/docker/runtime-image.ts) · [App plugin manifests](https://github.com/getsentry/junior-prod/tree/main/app/plugins)

## Where checks run

| Requirement | Owner |
| --- | --- |
| Validate a staged public tree or CLI contract | [jstack verification](maintenance.md). |
| Prepare tools or files for a Workspace | The Workspace setup script runs after checkout during snapshot preparation. Plugin manifests declare app dependencies and postinstall steps. |
| Check an action after it runs | An app plugin can use `afterToolExecute` to check the active Workspace and add guidance. |
| Run the Done gate after a commit | The production app's `jstack-gate` plugin runs `standards select` and `skill-paths` after a new commit in the jstack Workspace and adds a note with the matches. The note does not replace the gate in [maintenance](maintenance.md). |
| Hold pushes and drafts behind the gate | In the jstack Workspace, `jstack-gate` sends back a bash call that makes a new commit and pushes, and adds `when_checks_pass: keep_draft` to pull request calls that open or restore a draft without a choice. |
| Block or redirect a tool call | An app plugin can use `beforeToolExecute`. Scope it to the Workspace, tool, and destination. Test allow, deny, and irrelevant-Workspace paths in the app. Retain Git index and publication checks. |

[Workspace snapshot setup](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/operate/sandbox-snapshots.md) · [Plugin runtime hooks](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/extend/build-a-plugin.md#runtime-hooks) · [jstack-gate plugin](https://github.com/getsentry/junior-prod/blob/main/app/jstack-gate/plugin.ts)
