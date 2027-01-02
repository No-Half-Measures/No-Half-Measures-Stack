## T3 Code handoff

- When working in T3 Code, use `python $board t3-current` to check the current project thread. Creating an item with set or moving it into active automatically links a verified current T3 thread. For unrelated backlog work use `--t3 none`. This skips association and preserves existing links.
- For an existing relevant task, including one already active, use `python $board set TASK --t3 current`. A known, trusted thread ID or T3 link can replace current. Verify with get. Never select the latest thread, infer one from a title, or start a new thread to make a link. If no match is available, leave the task unlinked and mention the limitation. No messages are sent when linking.
- Detection checks T3CODE_THREAD_ID or an exact active Codex or Claude provider identity against T3's local project and worktree. A native provider ID is not a T3 thread ID. Context may be unavailable on some installations.


- In a real game's Open dashboard.cmd, open a task, expand Agent sessions and choose Start T3 thread. The local server probes the host CLI and T3 project. Only an explicit launch starts a thread. Static HTML offers launcher guidance. T3 Code is optional.
- The dashboard passes the GUID, title, project path and local link via stdin. The new agent reads project evidence locally. Prior launches are recorded under t3Threads. The local dashboard refreshes linked threads from the T3 project list every 15 seconds while visible. The task row shows the latest launch. Open task details for earlier threads and manual refresh. Click a status to open that thread in T3 Code. Waiting for you indicates pending user input. Finished describes the T3 run only. Offline, unavailable or unlisted threads have no verified live state. Do not assume completion, duplicate in-flight work, or retry an uncertain launch automatically.
- When receiving a T3 handoff, resolve the GUID in the indicated game, check the task and pending feedback, follow its scope, and report the direct task link. Never start another thread solely because a task mentions T3.

- In the live dashboard, expand Agent sessions on a linked task to read pending user questions. The bridge consults the local T3 statev2 projection read-only for waiting project threads. Only clicking Send answer calls t3 thread send with the reply over stdin. No answers are automatic. Confirm success only when T3 returns delivery answered for the matching request and thread. Grouped questions, multi-select, approvals, unavailable local data and unconfirmed deliveries require checking T3 Code. The CLI can queue a regular message if a question closes during delivery. Do not resend automatically.

## CLI sessions


### Link an existing CLI session

- Outside T3, use `python $board session-current` to check for an exact project match with CODEX_THREAD_ID, CLAUDE_CODE_SESSION_ID, ANTIGRAVITY_CONVERSATION_ID, CURSOR_CONVERSATION_ID or GROK_SESSION_ID. Creating or activating relevant tasks with set links the verified session. T3 takes precedence. For unrelated backlog work pass `--session none --t3 none`.
- For existing tasks use `python $board set TASK --session current` or supply a trusted exact `--session codex:ID`, `--session claude:ID`, `--session antigravity:ID`, `--session cursor:ID` or `--session grok:ID`. Check sessions with get. Do not pick the newest session or infer one by title. Missing, ambiguous or mismatched identities stay unlinked. These switches never launch or resume a provider.
- Cursor CLI needs a saved chat in the current workspace. Grok Build needs a matching session summary with the project folder and ID. If the CLI has not saved these yet, retry `session-current` after the turn and use `set TASK --session current` once verified.
- Linked means the native session was verified, not that it finished. No previous transcript is imported. Check that the native app is idle before explicitly resuming a session in the launcher. The dashboard tracks its own subsequent turns only.

### Start or reply to a dashboard session

- Use Open dashboard.cmd for the live controls. On a task, expand Agent sessions, choose a CLI and select Start session. This is an explicit user action that starts a potentially billable provider turn in the selected game. Do not launch sessions automatically. The dashboard uses the local signed-in CLI, never a provider API key entered on the board. Only launch in trusted projects.
- The live dashboard shows its own CLI turns, refreshed every five seconds. Select a session badge to read final responses and send another turn to the same session ID. Native Windows terminal resume is available between turns. External terminal or desktop activity is not synchronized. Permission prompts stay in the native client.
- For a dashboard-initiated turn that needs a decision, finish with DASHBOARD_QUESTION: and the question, optionally followed by one DASHBOARD_OPTION: line per option. For a permission or login blocker use DASHBOARD_BLOCKED: and explain what needs attention. A finished turn does not establish task completion.
- Session IDs and dashboard messages persist in .game-dashboard/agent-sessions.sqlite. Keep that database local and out of commits, builds and shared exports. Do not edit it manually. If a session appears unknown, check the provider before starting more work.
