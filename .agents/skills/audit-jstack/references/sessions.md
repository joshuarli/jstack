# Inspect Junior conversations that used jstack

Junior stores conversation messages, agent history, and tool results in a durable event log. Use `listAgents` to find conversation IDs, `searchConversationEvents` to find event sequence numbers, and `readConversationEvent` to verify specific events. Call deferred tools through `executeTool` with the exact `tool_name` and its `arguments`.

## Find candidates

1. Get `iso_utc` from `systemTime`. Use it as the exclusive end of the audit window. Subtract the requested duration, or seven 24-hour days by default, for the inclusive start.
2. Call `listAgents` with `after` set to the start and `before` set to the end, `participating: true`, `roots_only: true`, `include_archived: true`, and `limit: 25`. Use the requester's conversations as the candidate pool. Honor any additional conversation scope from the request. For a repo-scoped audit, verify repository use from the confirmed jstack events. `listAgents` filters on last activity, so omit `before` when the window ends now; otherwise a conversation that stays active during the audit drops out of the candidate pool.
3. Deduplicate by `conversation_id`. Skip the current audit, child agents as independent samples, and known test or eval conversations. If the result hits 25, use smaller, disjoint `after` and `before` ranges where useful. `listAgents` ranks the current team ahead of other results, so the last row is unsafe as a pagination cursor. Report any range you leave capped.

## Confirm Workspace use before reading for evidence

1. For each candidate, call `searchConversationEvents` with its `conversation_id`, `query: "switchWorkspace"`, `types: ["tool_result"]`, and `limit: 25`. Keep events with `data.toolName` exactly `switchWorkspace`. A query is ranked and can return other tools. Use `readConversationEvent` with the matching `conversation_id`, `seq`, and `limit: 4000` to verify the payload.
2. Require `type: "tool_result"`, `tool_name: "switchWorkspace"`, and `is_error: false`. Read the JSON in `text` and require `status: "ready"` and `workspace.name: "jstack"` for activation. A `building` result, a `$jstack` request, a title or summary match, or a tool's mention of the repository supplies no activation evidence. Skip conversations with no verified activation. Report inaccessible, purged, capped, or otherwise unverifiable histories as coverage gaps.
3. Use successful switches in `seq` order to bound the jstack portions of the conversation. A successful switch to another Workspace ends a jstack portion. An activation before the window can qualify when its jstack portion contains activity inside the window. Use the window and the verified portion together for audit evidence. If switch results were capped, narrow the `before_seq` or `after_seq` bounds to verify a portion or leave it out and report the gap.

## Sample what happened

- For a question, search only confirmed conversations. Pass their IDs, a focused `query`, and the applicable `after_seq` or `before_seq` bounds. Keep events whose `created_at` is inside the UTC window. Use small pages and read individual events to verify an argument, result, or correction. For chronological paging, omit `query` and follow `has_older` or `has_newer` with the corresponding sequence bound.
- For a skill load, verify a successful `readFile` or `bash` read of its `SKILL.md`, or a successful `loadSkill` for an app skill. An explicit invocation can establish intent. Check the load separately. A description in injected instructions is inventory evidence. Compare appropriate loads, forced loads, wrong loads, and costly skips. Judge whether the skill changed the result or effort. A small or incomplete sample supports a limited conclusion.
- For tools, delegation, and qualification, verify the call, its result, and what happened next. Distinguish correct guard behavior from a tool defect. A child conversation can support a confirmed parent finding through the parent's delegation call and returned result. Count the parent once.
- For corrections, check what the user asked for, what Junior did, and whether follow-up fixed it. Count each incident once across the transcript, commits, and reviews.

Keep raw transcript text in Junior. Cite conversation IDs and event sequence numbers in the private audit, with dates, counts, and short paraphrases. Use synthetic examples for public changes and public reports.
