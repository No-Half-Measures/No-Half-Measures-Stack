# Game Dashboard

**Public beta · 0.1.0-beta.3** · [MIT license](../../LICENSE)

Game Dashboard gives you and your coding agent a shared board inside each game project. Your agent can ask you to test a change. You can pause a clip, circle the problem and send the exact frame back with your answer. The next agent session can pick up where you left off.

No dashboard account or cloud service is required.

<!-- repository-tour -->
[← No Half Measures Stack](../../README.md)

**[Try the live demo](https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/)** · **[Download the beta ZIP](https://github.com/No-Half-Measures/No-Half-Measures-Stack/releases/download/game-dashboard-v0.1.0-beta.3/game-dashboard-0.1.0-beta.3.zip)** · [Install with your agent](#install-with-your-agent) · [First run](#first-run) · [Privacy](#privacy-and-trust)

<a href="https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="../../docs/game-dashboard/images/board.png">
    <img src="../../docs/game-dashboard/images/tour.gif" alt="Open the Drift Ridge demo. Tour the work board, playtests, timestamped feedback, bugs, before-and-after comparison, milestones and game health.">
  </picture>
</a>

[View a still screenshot](../../docs/game-dashboard/images/board.png)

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

Your agent can save a pair with the `compare` command in [SKILL.md](SKILL.md). **Compare** appears on a task once it has a saved pair. Older screenshots stay in the gallery until you or your agent pair them.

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
| Work with agents | Optional T3 Code, Codex, Claude Code and Antigravity session links and supported replies |

## Install with your agent

Give your coding agent the repository or the extracted Game Dashboard ZIP and paste this prompt.

> Install the game-dashboard skill from the supplied files in your supported skills directory. Use the folder containing SKILL.md, agents, assets and scripts. Check Python and run board.py mode in my project. If you support persistent instructions, add a short rule to use game-dashboard for game development, honor each project's auto/on/off setting and skip read-only work. Preserve my existing instructions. Don't start any paid sessions.

For manual installation, copy the complete `game-dashboard` folder into the agent's skills directory. For Codex, the default destination is `$HOME/.codex/skills/game-dashboard`. Check that `SKILL.md` sits directly inside it. Start a fresh session if the skill isn't visible.

## Skill updates

Open **Skill updates** above the project banner in the local launcher. The launcher and agent's first board listing share one GitHub check per installation every 24 hours. No background service runs. **Notify me daily** is the default. Choose **What's new**, **Update now**, or **Later** to snooze for a day. **Manual only** skips scheduled checks. **Install automatically** opts this installation into future daily upgrades, including betas. **Check now** only checks.

The updater checks the archive's SHA-256 against this repository's HTTPS manifest. This trusts the GitHub repository and its maintainers. Requests use public release URLs and include no project files or task data. Network failures leave the board usable. Local changes or extra files stop replacement. Backups and settings live under `NoHalfMeasuresStack` in local app data or the user state directory. **Restore previous version** works offline and switches to manual updates. Restart the launcher and your agent session after changing versions.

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

## Requirements and limits

- Python 3.9 or newer with SQLite and a modern browser. The core skill uses the Python standard library. The Windows launcher expects `python` on PATH. Windows and Edge have received the most testing.
- FFmpeg and FFprobe are optional for video previews, validation and frame extraction. Playback depends on browser codec support.
- T3 Code, Codex, Claude Code and Antigravity are optional. Install and sign in to the corresponding CLI for session controls. Session discovery depends on the provider version and available project metadata. A linked external session doesn't report all native activity. Finish work in the native client before resuming elsewhere.
- Game Health uses supplied measurements. Play Game needs a registered standalone build. Keep separate version folders if you want older builds to remain playable.

## Privacy and trust

Use the launcher only with trusted projects. Starting or resuming an agent can send task content to that provider, consume paid usage and modify project files. Launching a build runs local code. Review sensitive screenshots, logs and paths before sharing or streaming.

The helper writes `.game-dashboard/.gitignore` to exclude new dashboard files, including screenshots, clips, session records and the generated launcher. Git still tracks files already in the index. Check `git ls-files -- .game-dashboard` before publishing a game. Keep the folder out of builds, backups shared with others and public archives. The separate `.game-dashboard.json` stores project mode.

To update, replace the installed skill folder and restart the launcher. Keep the game's `.game-dashboard` folder to preserve its history. Run `python $board render` once if you need to regenerate the file view.

See the [skill instructions](SKILL.md) for commands and agent workflows.
