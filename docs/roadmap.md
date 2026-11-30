# Roadmap

This is the single plan for this repository: all current and future work, and the handoff for resuming it. Campaigns are sections below, and their items interleave in **Sequence**. "Resume the roadmap" means continue from **Status**.

## Status

**State:** idle.
**Campaign:** `jstack-derivation` — J1 through J5 accepted; closed.
**Integration:** `main` is pushed. The last content revision `9550c9b` is green, and this Status commit's run is green.
**Accepted:** J1 at `e20b2f2`; J2 at `c1c0fc7` with the sync fix at `5e8fe74`; J3 at `c64c2bb`; J4 at `6ea1d7a` (public, CI green); J5 at `9550c9b` (review fixes).
**Red or parked:** none.
**Next:** none. Later work is in **Later**.
**Resume:** "resume the roadmap" only if a **Later** item is started.
**Resume:** "resume the roadmap".

## Charter

- Decide and keep going. Record a decision only when a later slice depends on it; the README records classification decisions because the owner asked for them there.
- Within the owner's grant, proceed without waiting for approval. A plan does not provide missing permission. Park an item that needs authority outside the grant.
- Hard stops are few, and each parks the item: an irreversible or outside-the-repo action, a boundary this roadmap forbids, or a loop that cannot check anything.
- **Departure for this campaign:** J4 and J5 push `main` to `joshuarli/jstack` because a public repo with green CI is the owner's stated done condition. No other push is allowed, and a force-push never is.
- Fix an egregious problem met on the way, in its own commit, to a number: a `scripts/check` run over 60 seconds, a broken link, an invalid name or description, a budget overrun, or a forbidden token. Record anything smaller and leave it.
- Parity before optimization. This campaign has no optimization phase.
- Parallel lanes only for the disjoint sets named in **Sequence**. No two items are disjoint, so run them serially in the main checkout; do not create a worktree.
- Every commit is a Conventional Commit with `policy`, `skills`, `tooling`, `ci`, or `docs` as its scope. Put the item ID in the body. Code comments never cite this roadmap.
- An item ends on its acceptance command and the narrowest affected check. The full loop is `python3 scripts/check`; run it at the end of every item and before and after the push.
- After each accepted slice, rewrite **Status** in place: the accepted revision, whether `main` is green, any red or parked item with its cause and retry condition, and the next slice. The resume prompt stays "resume the roadmap".
- A failing item gets three attempts at the same cause. If a skill still cannot pass, drop it, remove it from `scripts/sync.list`, add its dropped row to the README, and continue. Record the drop in the final report. Do not weaken a check to admit it.

## Sequence

No two items own disjoint files. J1 creates the tools and the pilot tree; J2 edits every skill and `AGENTS.md`; J3 writes `README.md`; J4 changes git and GitHub state; J5 edits `docs/roadmap.md`. Run them serially.

### J1 — Pilot loop

**Owns:** `AGENTS.md`, `docs/performance.md`, `UPSTREAM`, `scripts/check`, `scripts/sync-from-usr`, `scripts/sync.list`, `.github/workflows/check.yml`, `.agents/skills/root-cause/`, `.agents/skills/benchmark-checklist/`, `.agents/skills/upgrade/`.
**Prerequisite:** none.
**Work:** write the instruction core from **P3** with the one-line index for `upgrade`; write the checker and sync script to **P4** and **P5**; copy `root-cause` as `keep` and `benchmark-checklist` and `upgrade` as `adapt`; pin the workflow action to **P9**.

**Acceptance:**

```sh
python3 scripts/check
sh scripts/sync-from-usr --dry-run ~/usr
```

The first prints one line per rule and `check: ok`; the budget line is at most 28672. The second prints `unchanged` for `root-cause` and `skip adapted` for `benchmark-checklist` and `upgrade`, and exits 0. Then prove the checker can fail, on a disposable copy:

```sh
rm -rf .work/tmp/neg
python3 - <<'PY'
import os, shutil
root = '.work/tmp/neg'
for dirpath, dirnames, filenames in os.walk('.'):
    dirnames[:] = [d for d in dirnames if d not in {'.git', '.work'}]
    for name in filenames:
        src = os.path.join(dirpath, name)
        dst = os.path.join(root, os.path.relpath(src, '.'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
PY
# In .work/tmp/neg, make one mutation at a time and run python3 scripts/check --root .work/tmp/neg:
# 1. change a frontmatter name so it differs from its directory
# 2. add a relative link to a missing file
# 3. add the literal ~/.agents to a skill
# 4. add 3000 bytes to AGENTS.md
# Each must exit 1 and name the rule; restore before the next.
```

J1 is green when the positive run passes, every mutation fails for its own rule, and `sh scripts/sync-from-usr --dry-run ~/usr` reports no unexpected writes. The pilot runs in under one second; record the measured time.

### J2 — Derive all skills and finalize the contract

**Owns:** `.agents/skills/**` except the three pilot directories, `AGENTS.md`, `scripts/sync.list`.
**Prerequisite:** J1.
**Work:** copy and adapt the remaining 50 skills by **P1** and the reference table in **Reference**; expand `scripts/sync.list` to 53 entries; replace `AGENTS.md` with the full contract, including the 29-line manual-only index; keep the three pilot skills consistent with their final form.

**Acceptance:**

```sh
python3 scripts/check
test "$(ls -d .agents/skills/*/ | wc -l)" -eq "$(rg -c '^(keep|adapt)[[:space:]]' scripts/sync.list)"
```

J2 is green when the checker passes and the directory count equals the list count; expect 53 and 29 manual-only. Any recorded drop changes both counts and the README. Do not add a skill.

### J3 — Write the derivation record

**Owns:** `README.md`.
**Prerequisite:** J2.
**Work:** write **P6**: what jstack is, the layout, the source URL and SHA, how to re-sync, the budget, a 77-row table with `kept`, `adapted`, or `dropped` and one reason each, and the decisions the owner should be able to check.

**Acceptance:**

```sh
python3 scripts/check
python3 - <<'PY'
import os, re
root = os.environ.get('USR', os.path.expanduser('~/usr'))
skills = os.path.join(root, 'dotfiles/base/.agents/skills')
source = {n for n in os.listdir(skills) if os.path.isfile(os.path.join(skills, n, 'SKILL.md'))}
readme = open('README.md', encoding='utf-8').read()
rows = re.findall(r'^\| `([a-z0-9-]+)` \| (kept|adapted|dropped) \| .+ \|$', readme, re.M)
assert len(rows) == len(source) == 77, (len(rows), len(source))
assert len({name for name, _ in rows}) == 77
assert {name for name, mode in rows if mode != 'dropped'} == {
    n for n in os.listdir('.agents/skills') if os.path.isdir(os.path.join('.agents/skills', n))
}
print('README reconciles with usr and the shipped tree')
PY
```

Set `USR` to the same checkout used for sync. J3 is green when the checker passes and the reconciliation prints its line.

### J4 — Publish and prove CI

**Owns:** no tracked files; sets the repository description and pushes `main`.
**Prerequisite:** J3.
**Work:** set the description to `Joshua Li's jstack mode for Junior, Sentry's Slack agent.`; push `main` without force; confirm the default branch is `main`; watch the `check` workflow. If it fails, fix the cause locally, push again, and repeat up to three times per cause.

**Acceptance:**

```sh
gh repo view joshuarli/jstack --json visibility,defaultBranchRef --jq '[.visibility, .defaultBranchRef.name]'
gh run list --branch main --limit 1 --json status,conclusion,headSha
python3 scripts/check
```

The first prints `["PUBLIC","main"]`. The second shows `completed` and `success` for `HEAD`. The third passes locally on the pushed tree.

### J5 — Close

**Owns:** `docs/roadmap.md` **Status**.
**Prerequisite:** J4.
**Work:** give the shipped tree one independent read-only review, using a child agent when one is available and otherwise a fresh pass with the `review` procedure. Fix only P1 and P2 findings, each in its own commit. Set **Status** to `idle`, name the last accepted content commit, state that `main` is green, and leave no red or parked item. Report the owner's requested summary. Push the Status commit and confirm its workflow run is green.

**Acceptance:**

```sh
python3 scripts/check
git status --short
gh run list --branch main --limit 1 --json conclusion
```

The worktree is clean apart from ignored `.work/`, the run is `success`, and **Status** says `idle`.

## Campaign: jstack-derivation

### Goal and state

Create `joshuarli/jstack`: a public, self-contained instruction-and-skill repository for Junior's `$jstack` mode, derived from `joshuarli/usr` at a recorded SHA, with a byte-budgeted `AGENTS.md`, sandbox-safe skills, a checker, a one-way sync script, a derivation record, and green CI.

State: `closed`; J1 through J5 accepted. The draft `plan.md` is merged into this section and deleted; this file is the only plan.

### Decisions

**Owner (2026-11-30):**

- **O1.** Build the repo from public `joshuarli/usr` and never modify `usr`. The source SHA is part of the record.
- **O2.** Publish `joshuarli/jstack` publicly and leave `main` green. The repository now exists and is empty; the draft's "create" step is already satisfied, so J4 pushes instead.
- **O3.** Treat the six Junior facts in the draft as constraints: the 32 KiB budget, the two hiding markers, file-read routing, no persona or tool-policy overrides, the sandbox inventory, and the two name clashes.
- **O4.** Record classification decisions in the README and report the URL, source SHA, counts, measured budget, and judgment calls.

**Prescribed:**

- **P1. Classification.** Drop a skill when a load-bearing part of its procedure needs a named harness, a local-only tool, a home path, session transcripts, model-tier routing, or a service the sandbox lacks, and the fix would mean authoring a new procedure. Adapt when the body is mostly portable and the edits are names, `/name` routing, links, or at most 15 lines of procedure. Keep when the body works after frontmatter normalization. Tie goes to drop. The 24 drops are: `accelerate`, `agent-browser`, `agent-desktop`, `audit-jstack`, `burn-down-the-backlog`, `campaign-winddown`, `cleanup`, `deslop`, `docs-refresh`, `hillclimb-preflight`, `linux-capsule`, `opencode-resync`, `orchestrate`, `pi-update`, `refactor-dashboard-ui`, `resume-session`, `session-handoff`, `sleep`, `standardize`, `stats-improve`, `stuff-registries`, `todo`, `vacation`, `webmcp`. Everything else is kept or adapted; the README records which and why. In particular, `todo` drops because its record format and ID allocation belong to the absent `todo` CLI, `orchestrate` drops because its tier/bridge/worktree contract has no clean child-agent map, and `campaign-plan` and `campaign-preflight` stay with a short in-skill replacement for the orchestrate campaign reference. Reverse a drop only if the owner names that skill as wanted; then adapt it, add it to the list, and record the new mode.
- **P2. Instruction budget.** The platform cuts at 32 KiB. `scripts/check` enforces `AGENTS.md` at most 8192 bytes, the parsed descriptions of listed skills at most 20480, and their sum at most 28672. Aim `AGENTS.md` at 7500 or less; the preflight draft measured 7220 bytes with the 29-line index, so there is no reason to pad and no need to cut a skill for bytes. The projected post-drop listing is 6133 bytes of descriptions plus `AGENTS.md`, about 13.0 KiB at the draft size.
- **P3. `AGENTS.md` shape.** Write `AGENTS.md` with these sections: purpose and non-override statement; the `$name`/`/<name>` routing rule; auto versus manual-only; the 29-line manual index in the exact form ``- `name`: when to use``; working rules; code; tests and verification; dependencies and performance; git and GitHub; environment; working files; replies; a link to `docs/performance.md` and to this roadmap. No persona, tone, Slack formatting, or tool-policy text. Keep the structured-data line honest: Python's standard library covers JSON, CSV, TOML, and XML, not YAML; use an existing project parser for YAML.
- **P4. `scripts/check` rules.** One Python 3 standard-library program, run from its own location, accepting `--root PATH` for a disposable copy. It prints one line per rule on success and `check: ok`; on a failure it prints `fail <rule> <file>:<line> <detail>`, repeats for each failure, prints `check: <n> failures`, and exits 1. A missing required file is a failure, not a crash. It fails when any of these hold:
  1. a `SKILL.md` lacks the `---` frontmatter, has a key other than `name`, `description`, or `disable-model-invocation`, has a `name` that differs from its directory, an empty or multi-line `description`, or a `disable-model-invocation` value other than `true`;
  2. a skill marked hidden by either marker lacks the other marker, or an `agents/` directory holds anything but `openai.yaml` and that file is not exactly `policy:` plus `  allow_implicit_invocation: false`;
  3. the budget exceeds any of the three limits in **P2**;
  4. a file in the instruction surface contains `~/`, `harnesses.json`, `Muse`, `OpenCode` (the last two case-insensitive), or `sh sync`;
  5. a relative Markdown link or image in a Markdown file under the repository, except `.work/`, does not resolve; anchors are not checked;
  6. a skill directory is named `agent-browser` or `docs-refresh`;
  7. a directory under `.agents/skills/` is missing from `scripts/sync.list`, or a list entry has no directory, an unknown mode, or a duplicate;
  8. a manual-only skill has no line in the `AGENTS.md` index, or the index names a skill that is not manual-only;
  9. a `uses:` in `.github/workflows/*.yml` is not a 40-character commit SHA.
  A description is the YAML scalar value: strip single or double quotes, decode double-quoted escapes, and reject a block scalar. The instruction surface is `AGENTS.md`, `UPSTREAM`, `docs/**/*.md` except `docs/roadmap.md`, `.agents/skills/**`, `scripts/sync.list`, and `.github/workflows/*.yml`. `README.md`, `docs/roadmap.md`, and `scripts/check` are excluded because they must be able to name the dropped harnesses and because the checker contains its own patterns. This scopes O3's "any tracked file" to the files Junior may act on; the alternative is a README that cannot explain a drop. Reverse it only if the owner wants a repo-wide zero-mention policy and accepts a README that cannot name the dropped harnesses.
- **P5. Sync contract.** `scripts/sync-from-usr` is a POSIX `sh` script. `scripts/sync.list` is whitespace-separated `keep|adapt` and skill name, with `#` comments. `scripts/sync-from-usr [--dry-run] [--force] [--allow-newer] PATH` requires `PATH/dotfiles/base/.agents/skills`, reads the list, and for each entry copies the skill through a temporary directory under `.work/tmp/`, stripping the `metadata` block and every `agents/` file that is not the policy-only `openai.yaml`, then prints `add`, `update`, `unchanged`, or `skip adapted` plus a final count. It exits 2 instead of stripping a `metadata` block that holds any key outside `opencode/`. It never touches `AGENTS.md`, `docs/`, `scripts/`, or the README. Without `--force` it never writes an `adapt` entry. It compares `git -C PATH rev-parse HEAD` with `UPSTREAM`, exits 2 on a dirty source checkout, and exits 2 without `--allow-newer` when the SHA differs. It reports a directory under `.agents/skills/` that is not in the list and exits 2. No network, no Python package outside the standard library.
- **P6. README.** Sections: what jstack is; layout; derivation from `UPSTREAM`; keeping in sync; the budget and what the checker enforces; the 77-row classification table sorted by source name; and the decisions a reviewer should check. The table's mode is `kept`, `adapted`, or `dropped`, with one reason. State the 29 manual-only count and link the `AGENTS.md` index. Record: the classification rule and tie-break; that kept bodies are copied and all frontmatter is normalized; that the 24 drops are harness, host, service, or CLI-bound; that `SKILLS.md` is not shipped because the `AGENTS.md` index and this table replace it; that no standards mirror, `design-cli` document, or campaign reference is shipped, and the affected skills state the rule they need inline; that no license is added because this is a personal configuration and nothing in the draft asks for one; and that the checker does not scan the README, this roadmap, or itself.
- **P7. Publishing.** Push `main` only to `joshuarli/jstack`, never force, never to `usr`. Set only the repository description; do not change visibility, add collaborators, create releases, or touch other settings. The first workflow run is the proof; local `scripts/check` is the fallback only if Actions is unavailable, and that is a parked item, not done.
- **P8. Docs.** Ship `docs/performance.md`, adapted from `usr`'s performance guidance with the quiet-host probe made conditional and the host-specific tool names removed. Do not ship `usr`'s instruction files, `SKILLS.md`, the `design-cli` standard, or `orchestrate`'s campaign reference. Adapt the skills that pointed at them by **P1**.
- **P9. Pinned action.** Resolve `actions/checkout` `v4` at build time with `gh api repos/actions/checkout/git/ref/tags/v4 --jq .object.sha`; the current value is `11d5960a326750d5838078e36cf38b85af677262`. The workflow has `permissions: contents: read`, runs on `push` and `pull_request`, and runs `python3 scripts/check`.
- **P10. Provenance.** `UPSTREAM` has two lines: `https://github.com/joshuarli/usr` and the 40-hex SHA. The recorded baseline is `4a98f5c748d66be30b146f3d2dcc4cfcf86c8ba9`. Use that tree: if the working checkout has moved, make a read-only clone under `.work/tmp/usr` and check out the recorded SHA. A newer source is a re-derivation, not a sync: with `--allow-newer`, update `UPSTREAM`, the README table, and the counts in the same commit. Never modify the source checkout.
- **P11. Close.** One independent read-only review, P1 and P2 findings fixed in their own commits, **Status** set to `idle` with the last accepted content revision and green `main`, and the owner's short report delivered in the reply. No new files at close.

**Delegated:**

- **D1.** The exact prose of each adaptation, provided it keeps the procedure and removes the harness, host, service, or path dependency.
- **D2.** The one-line README reason for each skill.
- **D3.** Commit granularity inside an item, provided every commit passes `python3 scripts/check` and has one coherent purpose.
- **D4.** Dropping a skill after three failed attempts, recorded in the README and the report.
- **D5.** A child agent for the J5 review if the environment provides one; otherwise the executor does the fresh pass itself.

### Baseline

- Source: `joshuarli/usr` at `4a98f5c748d66be30b146f3d2dcc4cfcf86c8ba9`, clean working tree, public.
- Source inventory: 77 skill directories. 45 `agents/openai.yaml` files: 44 policy-only, 1 interface-only on the dropped `agent-desktop`. 24 drops; 53 kept or adapted; 29 of those manual-only and 24 listed.
- Target: `joshuarli/jstack` is public, empty, and has no default branch. Local `main` has `008114a init` plus this roadmap; `origin` is configured and `gh` is authenticated with `repo` and `workflow` scopes.
- Known red: none. `scripts/check` does not exist yet, so there is no pre-existing failure to mistake for a regression.
- Budget: pilot `AGENTS.md` 7220 bytes; post-drop listed descriptions 6133 bytes; total 13353 bytes, 15319 under the 28672 gate and 19415 under the 32 KiB platform cut. At the 8192 hard limit the total is 14325 bytes.
- Loop: a throwaway prototype that copied, normalized, and link-scanned all 53 retained skills ran in 0.15 seconds. `scripts/check` must finish under one second locally; the workflow under one minute. Measure both and put the numbers in the final report.

### Acceptance

| Deliverable | Proof |
| --- | --- |
| `AGENTS.md` with routing, rules, and the 29-line index | `python3 scripts/check` budget line; `wc -c AGENTS.md` at most 7500 aimed, 8192 hard |
| 53 sandbox-safe skills, 24 dropped | checker; directory and `sync.list` counts in J2 |
| 29 manual-only skills hidden by both markers | checker rule 2 |
| Resolving links and no forbidden tokens | checker rules 4 and 5 |
| `scripts/sync-from-usr` with protection and drift check | J1 dry run, `--force` and `--allow-newer` behavior, idempotent second run |
| `scripts/check` that fails on each rule | J1 negative mutations |
| Pinned workflow | checker rule 9; `gh run list` success |
| 77-row derivation record | J3 reconciliation |
| Public repo with green `main` | J4 `gh repo view` and `gh run list` |
| Clean close | J5 checker, clean worktree, `idle` Status |

### Needs environment

- The build runs on this host with `~/usr` present. If it is absent, clone the public source without touching `usr`:

  ```sh
  rm -rf .work/tmp/usr
  git clone https://github.com/joshuarli/usr .work/tmp/usr
  git -C .work/tmp/usr checkout 4a98f5c748d66be30b146f3d2dcc4cfcf86c8ba9
  ```

  Then pass `.work/tmp/usr` to the sync and reconciliation commands.
- If GitHub Actions is disabled or the token loses the `workflow` scope, J4 parks with that cause and the owner runs `gh auth refresh -h github.com -s workflow` or enables Actions. Local `scripts/check` is not a substitute for O2's green CI.
- No other proof needs a host, service, or hardware.

### Execution boundary and non-goals

Authorized: create and edit files in this repository; commit locally; push `main` to `joshuarli/jstack`; set its description; read workflow runs and logs; read `usr` locally or clone its public source when the local checkout is absent; use the GitHub API for the action pin and run status.

Forbidden: modifying, committing to, or pushing `usr`; pushing to any other repository; force-pushing; rewriting pushed history; deleting the repository; changing visibility, collaborators, or settings other than the description and the default branch; adding secrets; adding a dependency or a second action; adding a skill that does not exist in `usr`; running a formatter.

Non-goals: testing inside a real Junior sandbox; a Junior-side installer or slash command; a `SKILLS.md`; a `.claude/skills` mirror; a license; a mirror of `~/.agents/standards`; optimization or performance work; releases or tags; keeping every source skill.

Contract changes the owner should see: the new public repository; `AGENTS.md` as Junior's repository instruction contract; the `.agents/skills` frontmatter and hiding-marker contract; the `scripts/check` rules and exit codes; the `scripts/sync-from-usr` CLI, allowlist, and `UPSTREAM` format; and this roadmap's **Status** as the resume handoff.

### Reference

The source layout is `dotfiles/base/.agents/skills/<name>/SKILL.md` plus optional `references/`, `agents/openai.yaml`, and supporting files. The target is `.agents/skills/<name>/` with the same relative layout. All 147 source links resolve; the 53 retained skills carry 71 links. After the drops, these are the edits the checker will force:

| Skill | Edit |
| --- | --- |
| `agent-first-cli` | Replace the `design-cli` path with the repository's CLI standards or the rules stated inline. |
| `architect` | Remove the `orchestrate` link; brief child agents with the same constraints and keep the comparison. |
| `bench-pyramid` | Point the performance link at `../../../docs/performance.md`. |
| `benchmark-checklist` | Same performance link. |
| `blast-radius` | Remove the `orchestrate` link; keep the review link. |
| `bug-report` | Remove the `laputa-systems` fork and home-path policy; keep the consent rule. |
| `campaign-plan` | Replace the `orchestrate` campaign-mechanics pointer with the serial-slice rule; make `DECISIONS.md` conditional. |
| `campaign-preflight` | Replace the three `orchestrate`/`audit-jstack` links; change the failure lens to `root-cause`; keep its own sequence rules. |
| `do` | Replace the `orchestrate` and campaign references; brief a Junior child agent with goal, owned files, and acceptance; replace the standards gate with the repository's rules. |
| `green` | Remove the `sleep` link. |
| `make-it-fast` | Point the performance link at `docs/performance.md`; remove the `experiment` and `rustybench` tool pointers. |
| `optimize-ci` | Remove the fleet-learning paragraph. |
| `refactor-web-ui` | Replace `agent-browser skills get core` with Junior's `agent-browser` skill. |
| `review` | Remove the `orchestrate` and home-path standards lines. |
| `rust-cli-lexopt` | Replace the `design-cli` pointer and description. |
| `simplify` | Point the performance link at `docs/performance.md`. |
| `status` | Replace `~/repos` with the current checkout or a named path. |
| `test-pyramid` | Fix both performance links, including the one in `references/measurement.md` at one deeper level. |
| `ultrareview` | Replace the `audit-jstack`, `docs-refresh`, standards, and `orchestrate` lane references with inline procedure; make `DECISIONS.md` conditional. |
| `ultratriage` | Remove the `todo`, `orchestrate`, and `burn-down-the-backlog` links. |
| `upgrade` | Remove the standards-file parenthetical. |

`scripts/check` is the authority on every link; the table is a map, not a substitute.

## Later

- Re-sync after `usr` advances: `scripts/sync-from-usr --allow-newer <usr-checkout>`, review the diff, update `UPSTREAM` and the README.
- A real Junior sandbox trial of `$jstack`, the skill listing, and the byte cutoff, when that environment is available.
- A new skill enters only through `campaign-plan` and preflight; the sync list never grows silently.
