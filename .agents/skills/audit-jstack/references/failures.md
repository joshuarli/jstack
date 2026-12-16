# Recurring failures and enforcement

Read this for stages 3 and 4. The goal is to change the system so the next agent cannot make the mistake again, without changing Junior for Conversations outside the jstack Workspace.

Assume every contributor is an agent that sees only the files it opened, copies the nearest example, and takes the shortest path that works.

## Find the classes

- Read user corrections, approval nudges, guard refusals and tool errors, fix and revert commits, review comments, and workaround comments. Group them by cause. A class needs two independent incidents; a fix and its review are one. Check whether the current rules or code still allow the mistake.
- Approval nudges, such as `$yea` or a bare "continue", are a class of their own. Pair each with the reply before it and the authority in force. A stop that asked for an effect outside that authority, such as a merge, a deploy, a push to a protected branch, a deletion, or a spend, is the rule working; the fix is a wider grant, not a guard.
- A runtime refusal that redirects to the right tool is a guard firing correctly. When the same refusal recurs, find the instruction or example that sends agents there.

## Fix each at the highest level that works

1. **Architecture.** One supported way per task. In Junior, that is a tool, a runtime refusal, or an app plugin hook: `beforeToolExecute` can redirect, deny, or replace a call's input, and `afterToolExecute` can add a note. Scope a jstack hook to the active Workspace and test the allow, deny, and other-Workspace paths.
2. **Types.** Make the bad state unwritable.
3. **Lint or checker.** `scripts/check` for jstack; the target repository's checks otherwise. Name the file or function to use instead.
4. **Behavior test.** The smallest independent oracle, or a synthetic `junior chat` request for skill routing.
5. **Instructions last,** for judgment calls only. Nothing fails when an agent skips them.

A change to `getsentry/junior` or `getsentry/junior-prod` stays compatible for other Conversations unless it obviously helps them too.

## Prove

Replay a real past input, such as the recorded command or tool arguments, against the guard. It must fail for the intended violation, and the intended behavior must pass. Keep a private replay out of the public repository; put a synthetic equivalent in public tests. State the limits. Put the evidence in the commit or PR body.

A rule that nothing enforces is a repeat: fix it higher in the same change. Drop a rule once its mistake can no longer happen.
