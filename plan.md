Create the public GitHub repository joshuarli/junior, derived from the public repo joshuarli/usr. Work unattended. Make every decision yourself and record it in the README. Do not modify joshuarli/usr.

WHAT THIS REPO IS FOR
joshuarli/junior is a personal instruction-and-skill repo for Junior, Sentry's Slack agent. When Joshua invokes "$jstack", Junior switches its Linux sandbox into a Workspace that checks out this repo at repos/junior. From then on, every turn includes:
- the root AGENTS.md as repository instructions;
- a list of the repo's skills that the model may choose on its own (name + description from SKILL.md frontmatter), from .agents/skills/<name>/SKILL.md (also .claude/skills; .agents wins on a name clash).
Facts about how Junior reads this repo (treat them as constraints):
1. Budget: AGENTS.md plus the listed skill names/descriptions share 32 KiB. Text past that is cut. Target: AGENTS.md <= 8 KiB, all listed descriptions <= 20 KiB.
2. Junior hides a skill from its list when the frontmatter has `disable-model-invocation: true`, or when agents/openai.yaml has `policy: allow_implicit_invocation: false`. Hidden skills still exist on disk.
3. Junior reads repo skills with a file read. They are not slash-injected and not loadable by name. References inside a skill resolve relative to the skill directory.
4. AGENTS.md ranks below Junior's own system prompt and below the user's direct instructions. It must not set persona or tone, or try to change tool policy, approvals, or safety rules.
5. Junior's environment: an ephemeral Linux sandbox with git, gh, bash, node/pnpm, python3, and ripgrep. There is no home-directory sync, no ~/.agents, no ~/.local/bin, no macOS, no tailnet, and no local daemons. Its tools: bash, readFile/editFile/writeFile, child agents (startAgent with explore/reviewer types, messageAgent), GitHub PR tools, and Slack replies. It asks people questions only through a question card.
6. Junior already ships skills named agent-browser and docs-refresh. Do not ship skills with those names.

STEPS
1. see ~/usr
2. Inventory dotfiles/base/.agents/skills/* (about 77 skills), dotfiles/base/.agents/instructions/*.md, SKILLS.md, and the docs they link to.
3. Classify each skill: keep, adapt, or drop.
      - Keep: harness-agnostic engineering-method skills whose body works in the sandbox as-is.
      - Adapt: skills that are mostly agnostic but mention a harness, a home path, subagents, or slash commands. Rewrite those parts to the Junior equivalents above. For example: "subagent" means a Junior child agent, and "/name" means "when the person names it".
- Drop: skills that need a specific harness, host, or local machine, such as Muse, Pi, OpenCode, Codex/Claude CLI specifics, the mail hub, sync, launch shims, desktop/GUI control, session resume/handoff, sleep or vacation scheduling, harnesses.json, or ~/ paths with no sandbox equivalent. Also drop the two name clashes from fact 6. Default candidates to inspect: opencode-resync, pi-update, resume-session, session-handoff, linux-capsule, agent-desktop, sleep, vacation, orchestrate (adapt it only if it maps cleanly to child agents). Decide by reading each body, not by name.
      - Keep each skill's manual-only status from usr. Copy agents/openai.yaml files that set allow_implicit_invocation: false. Do not ship other harness-specific files under agents/.
4. Write AGENTS.md (<= 8 KiB). It should contain:
      - A two-line purpose statement: this is Joshua Li's jstack mode for Junior.
      - The distilled harness-agnostic rules from usr's instructions: coding standards, performance, structured data, and whatever else is agnostic. Merge them; do not paste whole files. Put longer material in docs/ and link it.
      - A routing rule: "When the person names a skill as $<name> or /<name> and .agents/skills/<name>/SKILL.md exists in this repo, read that file and follow it, even if the skill is manual-only."
      - One line per manual-only skill (name: when to use), so a person can find them. Keep it short.
      - Nothing about persona, tone, Slack formatting, or overriding Junior's rules.
5. Put the skills at .agents/skills/<name>/ with their references/ and scripts/ intact. Fix any paths that pointed into usr's layout. Each frontmatter `name` must equal its directory name. Descriptions must be non-empty.
6. Add provenance and re-derivation:
      - UPSTREAM: the usr repo URL and the SHA you derived from.
      - scripts/sync-from-usr (POSIX sh): takes a path to a usr checkout and re-copies only the kept and adapted skills, which it reads from a checked-in allowlist (scripts/sync.list). It never overwrites a skill marked "adapted" in the list without --force, and it prints the diff summary. It uses no network and no Python dependencies outside the standard library.
      - scripts/check (POSIX sh, or Python using only the standard library) that fails when:
          - a SKILL.md frontmatter is invalid, or its name does not match its directory;
          - AGENTS.md plus the descriptions of listed (not manual-only) skills exceed 28 KiB;
          - any tracked file mentions ~/.agents, ~/.local/bin, harnesses.json, Muse, OpenCode, or `sh sync`;
          - a relative markdown link does not resolve;
          - a skill named agent-browser or docs-refresh exists.
      - A GitHub Actions workflow that runs scripts/check on push and pull_request, with actions pinned to full commit SHAs.
7. README.md: what jstack is, how it is derived, how to re-sync, and a table of every usr skill with kept/adapted/dropped and a one-line reason.
8. Run scripts/check until it passes. Then create the repo with `gh repo create joshuarli/junior --public`, push main, and confirm that the workflow passes.

DONE MEANS
- github.com/joshuarli/junior is public, CI is green, and scripts/check passes locally.
- Output a short report: the repo URL, the usr SHA, kept/adapted/dropped counts, the measured byte budget (AGENTS.md + listed descriptions), and any judgment calls a reviewer should check.
