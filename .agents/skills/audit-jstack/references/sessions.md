# Inspect Junior conversations that used jstack

Junior stores each conversation's messages, agent history, and tool results in a durable event log. `listAgents` finds conversations, `searchThreadEvents` finds events, and `readThreadEvent` reads one event in full. They are deferred tools: call them through `executeTool` with the exact `tool_name`, or directly as `tools.listAgents(...)`, `tools.searchThreadEvents(...)`, and `tools.readThreadEvent(...)` inside `codemode`. A script cannot call `searchTools` or `executeTool`, and it starts at most 10 calls before it awaits.

## Collect in Code Mode

Run each collection step as one script that returns only what the next decision needs.

1. **Candidates.** Get `iso_utc` from `systemTime`. Use it as the exclusive end of the window, and subtract the requested duration, or seven 24-hour days, for the inclusive start. In one script, call `listAgents` over disjoint `after` and `before` ranges with `participating: true`, `roots_only: true`, `include_archived: true`, and `limit: 25`. Omit `before` on the newest range, because `listAgents` filters on last activity and a conversation active during the audit would drop out. Deduplicate by `thread_id` and return `thread_id`, `updated_at`, and title. A range that returns 25 rows is capped: split it, or report it. `listAgents` ranks the current team first, so its last row is not a pagination cursor. Skip the current audit, child agents as independent samples, and known test or eval conversations. Honor any extra scope in the request.
2. **Activation.** For batches of at most nine candidates, call `searchThreadEvents` with `thread_id`, `query: "switchWorkspace"`, `types: ["tool_result"]`, and `limit: 25`. The query is ranked and returns other tools, so keep events whose `tool_name` is exactly `switchWorkspace`. Read each kept event with `readThreadEvent` and `limit: 4000`. Return, per conversation, each switch as sequence number, time, Workspace name, `status`, and `is_error`. A search excerpt is truncated and never proves `status`.
3. **Questions.** Search only confirmed conversations, in one script, with a focused `query`, `types`, and `after_seq` or `before_seq` bounds. Return the sequence number, time, tool name, and a short excerpt. Read single events only to verify an argument, result, or correction.

Each search event has `seq`, `created_at`, `type`, and, for tool events, `tool_name` and `tool_call_id`. A `readThreadEvent` result has `type`, `tool_name`, `is_error`, and `text`. A search without `query` returns empty excerpts: page by sequence bounds and read events for content. An `assistant_message` shows the tool call and its arguments. `tool_execution_started` and `guardian_action_reviewed` sit between a call and its result.

## Confirm Workspace use before reading for evidence

1. Require `type: "tool_result"`, `tool_name: "switchWorkspace"`, and `is_error: false`, and JSON in `text` with `status: "ready"` and `workspace.name: "jstack"`. A `building` result, a `$jstack` request, a title or summary match, or a tool's mention of the repository is no activation evidence. Skip conversations with no verified activation. Report inaccessible, purged, capped, or otherwise unverifiable histories as coverage gaps.
2. Use successful switches in `seq` order to bound the jstack portions. A successful switch to another Workspace ends a portion. An activation before the window qualifies when its portion has activity inside the window. Use the window and the portion together. A `jstack-gate` note in a tool result also shows that the jstack Workspace was active for that call.

## Code Mode and tool calls

1. **Split** parent and child conversations. A child reports to its parent in an `agent-result` message. Count a child's calls in its own `thread_id`, and the parent's delegation once.
2. **Trace one useful result.** Pair calls and results by `tool_call_id`. Count model turns (`assistant_message` events) per verified result, `codemode` scripts and the tool calls each lists, independent reads issued one per model turn that one script could batch, dependent steps chained, results filtered in a script against results returned raw, spilled outputs (`[cut: ... full: /tmp/jr/spills/...]`), repeated reads of one file or event, retries, and human interventions. A single direct call can be optimal.
3. **Charge the whole path.** Events record no token counts. `guardian_action_reviewed` and embedding events record `costUsd` for their own work only. Use the characters of tool results and assistant messages as labeled proxies, and name the costs you cannot see. Report verified completions, failures, and unknowns separately. Never infer savings from adoption or compare unlike tasks as a speedup.
4. **Contrast** a compact success with a costly trace. Could one script discover inputs, fan out independent reads, join or filter records, and return a verdict plus actionable exceptions? Look for forced round trips: a lookup before every call, a guard refusal and retry (runtime egress refusals, `switchWorkspace` issued beside another call), or `searchTools` for a tool the context already names. Preserve checks, authorization, and useful error detail.
5. **Locate the first obstacle.** Can a script discover the tool and its arguments, pass stable IDs between bounded structured results, tell failure from empty success, and verify the final state? Propose the smallest deletion, tool, guard, or instruction change, and say how to replay the recorded inputs to verify it.

## Skills

- Verify a load: a successful `readFile` or `bash` read of its `SKILL.md`, or a successful `loadSkill` for an app skill. An explicit invocation establishes intent; check the load separately. A description in injected instructions is inventory evidence only.
- Classify loads as right, wrong, or forced. Read skips where the situation occurred, and classify each as a costly miss or a harmless skip.
- Read what the session did next. A skill that loads and is ignored needs a rewrite. A skill that is followed without improving the result or its cost is a fold or demote candidate. Under about 20 eligible conversations is too little for a verdict.

## Tools, guards, delegation, and corrections

- Verify the call, its result, and what happened next. Tag each item as a defect, a guard firing correctly, or a papercut. A child conversation supports a parent finding through the parent's delegation call and returned result.
- For corrections, check what the user asked for, what Junior did, and whether follow-up fixed it. Count each incident once across the transcript, commits, and reviews.

Keep raw transcript text in Junior. Cite conversation IDs and event sequence numbers in the private audit, with dates, counts, and short paraphrases. Use synthetic examples for public changes and public reports.
