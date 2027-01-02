# Game Dashboard

**Public beta · 0.1.0-beta.19** · [MIT license](../../LICENSE)

Game Dashboard keeps tasks and playtest feedback in your game folder. When your agent asks you to test a change, pause a clip and circle the problem. The next time your agent opens the board, it can see your reply and the frame you marked.

The board runs locally. You don't need a dashboard account.

<!-- repository-tour -->
[← No Half Measures Stack](../../README.md)

Send a task to **T3 Code**, **Codex**, **Claude Code**, **Cursor**, **Grok Build** or **Antigravity** from the installed dashboard. [See how it works](#send-a-task-to-your-agent).

**[Try the live demo](https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/)** · **[Download the beta ZIP](https://github.com/No-Half-Measures/No-Half-Measures-Stack/releases/download/game-dashboard-v0.1.0-beta.19/game-dashboard-0.1.0-beta.19.zip)** · [Install with your agent](#install-with-your-agent) · [First run](#first-run) · [Privacy](#privacy-and-trust)

<a href="https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/game-dashboard/images/board.png">
    <img src="../../docs/game-dashboard/images/tour.gif" alt="Open the Drift Ridge demo. Tour the work board, playtests, timestamped feedback, bugs, before-and-after comparison, milestones and game health.">
  </picture>
</a>

[View a still screenshot](../../docs/game-dashboard/images/board.png)

## Send a task to your agent

Open `.game-dashboard/Open dashboard.cmd` in a trusted game project. Choose a task or bug and expand **Agent sessions**.

- For **T3 Code**, select **Start T3 thread** to use the project's default provider and model.
- For **Codex**, **Claude Code**, **Cursor**, **Grok Build** or **Antigravity**, choose the agent under **CLI agents** and select **Start session**.

The agent gets the task link and ID, with instructions to check the description, feedback and linked media. Open the session badge to follow progress and answer supported questions. Handle permission prompts in the agent’s own app.

### T3 Code

Start a thread for the checkpoint task, answer the agent’s question about where to move it, then select the status badge to open the linked thread in T3 Code.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/game-dashboard/images/t3-thread.png">
  <img src="../../docs/game-dashboard/images/t3-thread.gif" alt="Simulated T3 Code thread. The developer starts a thread, sees Waiting for you, chooses After the landing and gets confirmation that the answer was delivered.">
</picture>

[View the T3 Code question as a still image](../../docs/game-dashboard/images/t3-thread.png)

### Codex, Claude Code, Cursor, Grok Build and Antigravity

Choose a CLI agent and start a session. For Cursor, install and sign in to `cursor-agent`. For [Grok Build](https://github.com/xai-org/grok-build#installing-the-released-binary), use `grok`. This example shows Claude Code working on a helmet visibility bug.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/game-dashboard/images/agent-session.png">
  <img src="../../docs/game-dashboard/images/agent-session.gif" alt="Simulated Claude Code session. A developer opens a helmet visibility bug, starts a session, chooses a pale outline and reads what to test at the jump.">
</picture>

[View the session controls as a still image](../../docs/game-dashboard/images/agent-session.png)

Both examples use simulated sessions. Live sessions require the corresponding local CLI and sign-in, and may incur charges. The browser demo cannot start sessions.

## Try the demo

Download [the standalone Drift Ridge demo](../../docs/game-dashboard/index.html) and open it in a browser. On GitHub, use **Download raw file** on the file page. If you already cloned this repository, open `docs/game-dashboard/index.html` directly. No Python, game engine or agent needed.

1. Choose **Review clip** and select the **00:02.125** timeline note. Can you spot the rider against the trees?
2. Choose **Note at current time** → **Draw on frame**. Add an arrow, apply the marks and send a comment.
3. Open **Before & after** and drag the divider to compare the morning and dusk palettes.
4. Add a bug with **Add work** and find it under **Known issues**.

Drift Ridge is a fictional project. The media is embedded and demo edits stay in the current tab. Reload to reset. The demo previews builds and uses sample measurements. It cannot launch a game, start a paid session or send your feedback to an agent.

### Show exactly where a bug happens

Select a timeline note to jump to the matching frame. The note, time and marked still stay linked to the original clip.

![Video review paused at 2.125 seconds with the rider circled and the corresponding timeline note](../../docs/game-dashboard/images/video.png)

<details>
<summary>See the drawing tools and a complete playtest task</summary>

Use circles, arrows, freehand lines and text on screenshots or paused video frames.

![Drawing an arrow and a circle on the paused frame with the markup toolbar open](../../docs/game-dashboard/images/markup.png)

A task can hold a checklist, related bugs, screenshots, clips, an agent question and your test result. Each task has a stable ID and a link.

![Dusk lighting task showing a formatted checklist, related issue, screenshots, video and a drafted reply](../../docs/game-dashboard/images/task.png)

</details>

### Compare two captures

**Before & after** shows saved pairs only. In the local launcher, choose **Pair screenshots**, select a task, then preview the same scene before and after the change. Choose **Save pair**. You can also pair two project-wide captures. **Unlink pair** keeps both files in the gallery.

Your agent can save a pair with the `compare` command in [SKILL.md](SKILL.md). Once a task has a saved pair, open **Compare** on that task. Both shots stay in the gallery.

![Comparison slider dividing morning and dusk screenshots on the same mountain slope](../../docs/game-dashboard/images/compare.png)

### Follow progress across builds

Group tasks into milestones and check which issues still block a playable build. Record FPS, memory, build size and error counts for the same test scenario to see what changed.

![Game Health comparing two fictional builds over the same descent](../../docs/game-dashboard/images/health.png)

<details>
<summary>See milestone progress and linked work</summary>

![Two milestones with progress bars and linked tasks grouped under each goal](../../docs/game-dashboard/images/goals.png)

</details>

<!-- /repository-tour -->
## What the installed skill adds

| While you work | What the dashboard keeps |
| --- | --- |
| Plan and implement | Tasks, bugs, related work, milestones and searchable design notes |
| Review changes | Live updates, unseen changes, screenshots, annotated clips and a playtest queue |
| Verify a fix | Reproduction steps, logs, version details, build history and measured performance |
| Work with agents | Optional T3 Code, Codex, Claude Code, Cursor, Grok Build and Antigravity session links and supported replies |

## Install with your agent

Give your coding agent the repository or the extracted Game Dashboard ZIP and paste this prompt.

> Install the game-dashboard skill from the supplied files in your supported skills directory. Use the folder containing SKILL.md, agents, assets and scripts. Check Python and run board.py mode in my project. If you support persistent instructions, add a short rule to use game-dashboard for game development, honor each project's auto/on/off setting and skip read-only work. Preserve my existing instructions. Don't start any paid sessions.

For manual installation, copy the complete `game-dashboard` folder into the agent's skills directory. For Codex, the default destination is `$HOME/.codex/skills/game-dashboard`. Check that `SKILL.md` sits directly inside it. Start a fresh session if the skill isn't visible.

## Skill updates

Open **Skill updates** above the project banner. By default, the launcher and your agent share one GitHub check every 24 hours while you use the board. No background service runs.

Choose **What's new** to read the release notes, **Update now** to install, or **Later** to snooze for a day. **Check now** checks without installing.

Choose **Manual only** to stop scheduled checks. **Install automatically** applies future releases, including betas, to all projects using this installation.

The updater compares the ZIP's SHA-256 with the value this repository publishes over HTTPS. You trust the repository maintainers when you install an update. Checks send no game files or task data. You can still use the board offline. The updater stops if it finds local edits or extra files in the skill folder.

**Restore previous version** works offline and switches updates to manual. The updater stores backups and settings under `NoHalfMeasuresStack` in local app data or your user state directory. Restart the launcher and your agent session after changing versions.

For older installations, install the complete new skill folder once, saving any customizations first. The game project's `.game-dashboard` folder stays in place. For a Git checkout use Git to update.

## First run

Open a game project and ask your agent to **use game-dashboard, create a playtest task and open the dashboard**. For a new game without engine files, tell the agent that it's a game.

Or run these PowerShell commands in the game's root after installing for Codex.

```powershell
$board = Join-Path $HOME ".codex/skills/game-dashboard/scripts/board.py"
python $board mode
python $board init --name "My game"
python $board serve
```

If detection misses the game, run `python $board mode on` before initialization. Use `mode off` to pause automatic tracking or `mode auto` to restore detection. These preferences are per project.

On Windows, reopen the board with `.game-dashboard/Open dashboard.cmd`. Elsewhere, run the same Python script with `serve`. Close the launcher or press Ctrl+C to stop it. The generated `index.html` also works as a limited file view. Use the launcher for live agent controls, editing existing descriptions, asset previews and game launches.

## Customize the dashboard

Choose **Customize dashboard** in the sidebar or under **More** on smaller screens. Uncheck the views you want to hide and select **Save layout**. You can also hide the Play game button, agent controls and badges, screenshots sidebar or recent changes. **Show all** enables every section and sets every agent to **Show**.

Under **Agents**, choose **Auto**, **Show** or **Hide** for each agent, then select **Save layout**. Auto is the default. The launcher checks for local CLI tools and the T3 Code desktop app when you load the page. Detection does not verify sign-in or start a session. Restart the launcher after changing PATH. In the standalone HTML file, Auto hides agents because the browser cannot check local installations.

Use **Show** for an undetected agent to see setup help in the launcher. **Use Auto for all agents** clears individual overrides when you save. Agents hidden in beta.17 stay hidden until you change them.

Hidden agents disappear from the task controls, session history, badges and waiting counts. Turn off **Agent sessions and badges** to hide all agents without changing your individual choices. Turn it back on to restore them.

The layout applies to this project in this browser at the current dashboard address. Hiding a section keeps its data. Agents can still link tasks and continue running. The demo resets when you reload.

## Switch work list views

The work list starts in **Compact** view. Each row shows a type icon, title, priority and status. Red double and single chevrons mark critical and high priority. Expand **Your tasks** to see feedback requests and clips. Completed assignments stay under **Resolved tasks** and are excluded from the count. Select a row to open the full task. Use the list icon beside **Work list** to switch between compact rows and detailed cards.

Both views show **In progress** first, then **To verify**, **Blocked**, **Planned** and **Done**. Within each status, higher priorities come first, then the most recently updated tasks.

Expand **Completed tasks** at the bottom to see finished work. Searching or filtering for matching tasks opens that section automatically.

In the local launcher, linked tasks show a live badge for each provider alongside priority and status. **Waiting for you** takes priority over other sessions from the same provider. Select a CLI badge to read or reply, or a linked T3 badge to open the thread in T3 Code. The task status stays separate from the agent’s status.

Your browser remembers the view for each project when local storage is available. **Reset** clears the work list filters and keeps your view. The public demo resets on reload.

## Open a task from chat

Click or tap outside a task to close it. If you have unsent feedback, the dashboard asks before discarding it.

Run `python $board link` for the dashboard or `python $board link DR-02` for a task. Replace DR-02 with your task ID, GUID or an older task link. Agents use these same links in chat.

The launcher remembers one local port per project on this computer. Open the same project again and your saved task links work at the same address. Opening the launcher twice reuses the running dashboard. The board must be running for HTTP links to work. When it is closed, the helper returns the saved HTML link. **Copy link** uses the board you have open.

If another app takes the saved port, the launcher prints a warning and uses a temporary address. Close the other app and restart the launcher to restore your saved links. Copied or moved projects can have different addresses.

### Restore a link from an older version

The launcher can recover the last port if the previous version left a matching launcher record. Otherwise, close the dashboard and run `python $board serve --port 23456` once in the game folder. Replace `23456` with the number after `127.0.0.1:` in your old link. The launcher saves the port if it can open it. Only links using that port will work directly. For other old links, pass the full link in quotes to `python $board link` to get the current address.

## Requirements and limits

- Python 3.9 or newer with SQLite and a modern browser. The core skill uses the Python standard library. The Windows launcher expects `python` on PATH. Windows and Edge have received the most testing.
- FFmpeg and FFprobe are optional for video previews, validation and frame extraction. Playback depends on browser codec support.
- T3 Code, Codex, Claude Code, Cursor, Grok Build and Antigravity are optional. Install and sign in to the corresponding CLI for session controls. Cursor CLI and Grok Build can link new or newly active tasks to the current session when its ID and saved project metadata match. Use `session-current` to check. The dashboard skips ambiguous or unverified matches. A linked external session doesn't report all native activity. Finish work in the native client before resuming elsewhere.
- **Game health** shows measurements you or your agent record. **Play game** needs a registered standalone build. Keep each version in its own folder to replay older builds.

## Privacy and trust

Use the launcher only with projects you trust. Starting or resuming an agent can send task details to its provider, incur charges and change project files. Launching a build runs local code. Check screenshots, logs and file paths for private details before sharing or streaming.

The helper writes `.game-dashboard/.gitignore` to exclude new dashboard files, including screenshots, clips, session records and the generated launcher. Git still tracks files already in the index. Check `git ls-files -- .game-dashboard` before publishing a game. Keep the folder out of builds, backups shared with others and public archives. The separate `.game-dashboard.json` stores project mode.

Keep the game's `.game-dashboard` folder when you [update the skill](#skill-updates). It contains your project history. Run `python $board render` to refresh a saved HTML view.

See the [skill instructions](SKILL.md) for commands and agent workflows.
