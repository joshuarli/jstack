# jstack

jstack is Joshua Li's personal working mode for Junior, Sentry's Slack agent. It adds repository instructions, skills, and coding standards to a Junior conversation.

## Turn on jstack

Send `$jstack` in a conversation with Junior in the Sentry Slack app. Junior switches to the `jstack` Workspace and updates the jstack checkout. Send the request in the same message or continue in that conversation. If you only send `$jstack`, Junior confirms the switch with the short commit SHA.

The mode stays active while the sandbox uses the jstack Workspace. If you switch Workspaces, send `$jstack` again to return.

Run `$audit-jstack` in that Workspace to audit the instructions and the past seven days of jstack conversations. Use `$audit-jstack past 2h` for a shorter window. [Audit workflow](.agents/skills/audit-jstack/SKILL.md)

For help with jstack, contact Joshua Li. This repository has no license file.
