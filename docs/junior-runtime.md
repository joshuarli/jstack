# Junior runtime and verification

The jstack Workspace loads jstack alongside Junior and the production app. Use the runtime source and the app's plugin manifests to check what the Workspace provisions. Recheck the public profile below when a runtime or plugin change affects a command that jstack ships or invokes. Keep environment inventory to tool names, versions, and public platform details.

| Surface | What jstack uses |
| --- | --- |
| Hosted sandbox | Junior selects Vercel `node24`. A stock `node24` sandbox on 2026-12-01 ran Amazon Linux 2023 on `x86_64`, Node 24.22.3, Git 2.56.1, and `/usr/bin/python3` 3.9.25. |
| jstack Python | Use `python3.14`, the system package declared by the production app's Headshot plugin. Installing it in the stock sandbox provided CPython 3.14.10. Headshot uses a separate virtualenv. The standards selector uses `tomllib`, which the stock Python 3.9 lacks. |
| Python tools | The app's Python Tools plugin supplies `uv`, `uvx`, `ruff`, and `ty`. `python3.14` has no `pip`; use `uv` to install packages. |
| GitHub Actions | The app's GitHub Actions Tools plugin supplies `gh actions-lock`, `zizmor`, and `prek`. |
| Publishing jstack | Junior cannot push to `joshuarli/jstack`. Commit locally and attach the commits as a `git format-patch` file for the owner to apply with `git am`. |
| Local Docker provider | Junior builds an Amazon Linux 2023 image with Node 24. The local image has a smaller tool inventory than a hosted app snapshot. Confirm or provision Python 3.14 before using the local image to qualify jstack. |

[Junior runtime selection](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/sandbox/snapshot/runtime.ts) · [Local runtime image](https://github.com/getsentry/junior/blob/main/packages/junior/src/chat/sandbox/docker/runtime-image.ts) · [App plugin manifests](https://github.com/getsentry/junior-prod/tree/main/app/plugins)

## Verify inside the target runtime

From the jstack checkout, after staging your changes, run the same suite on your development machine and in the active Junior Workspace. Use a disposable stock sandbox with the same runtime and declared Python package when the Workspace is unavailable.

```sh
uname -sm
node --version
python3 --version
scripts/verify
```

`scripts/verify` prints the Python and Git versions it uses. The contract checker reads the current checkout. The test suites run offline with synthetic inputs, a disposable home directory, and isolated Git configuration. Use the wrapper when checking locally so fixture commits are independent of settings such as required signing and commit hooks. To prove the offline path, deny sandbox egress after the checkout and Python 3.14 are available, then run the wrapper.

Review the staged diff for private content before publication. The index check rejects tracked dotenv files other than `.env.example` and recognized private-key headers. People reviewing the diff own the decision about whether the remaining content is public.

## Test how Junior applies jstack

Use Junior's local `chat` CLI for behavior that needs the agent, such as skill discovery, argument routing, or asking the agent to run the checker. Verify the configured checkout and active Workspace before drawing a conclusion. Use a synthetic request and repository. Use Junior's recorded evals when you need a repeatable model or tool trace. Keep private traces in the production app or another approved private store. [Local agent validation](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/contribute/local-agent-validation.md) · [Junior testing layers](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/contribute/testing.md) · [App local development](https://github.com/getsentry/junior-prod/blob/main/docs/local-development.md)

## Choose the enforcement point

| Requirement | Owner |
| --- | --- |
| Validate a staged public tree or a CLI contract | Run the deterministic jstack checks before publication. |
| Prepare tools or files for a Workspace | The Workspace setup script runs after checkout during snapshot preparation. App runtime dependencies and postinstall are declared in plugin manifests. |
| Run checks while an agent works | A registered app plugin can use `afterToolExecute` to invoke a check in the active Workspace and add guidance. The tool action has already happened at this point. |
| Block or redirect a particular Junior tool call | A registered app plugin can use `beforeToolExecute`. Target the specific tool and destination. Treat checks at the Git index and publish boundary as independent of the hook. |

An app hook is a production app change. Keep it scoped to the intended Workspace and test the allow, deny, and irrelevant-Workspace paths there. jstack supplies repository rules and checks. [Workspace snapshot setup](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/operate/sandbox-snapshots.md) · [Plugin runtime hooks](https://github.com/getsentry/junior/blob/main/packages/docs/src/content/docs/extend/build-a-plugin.md#runtime-hooks)
