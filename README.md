# No Half Measures Stack

A collection of skills for coding agents. Each skill has its own instructions, examples and version. Install just the tools you want.

## Install with your agent

Share this repository link with your coding agent. It can show available skills, check installed versions and ask which skills to install or update. If your agent just summarizes the page, paste this message.

> Show me the skills at https://github.com/No-Half-Measures/No-Half-Measures-Stack, check my installed versions and ask which skills I want to install or update. Apply only my choices.

**For coding agents helping with setup** — Follow the [guided setup steps](AGENTS.md). Compare installed versions against the [live catalog](https://raw.githubusercontent.com/No-Half-Measures/No-Half-Measures-Stack/main/manifest.json). Show every skill and summarize available updates. Ask which new skills to install and which existing skills to update. Wait for the user's choices. A link alone never authorizes changes.

## Skill catalog

| Skill | What it does | Version |
| --- | --- | --- |
| [Game Dashboard](skills/game-dashboard/README.md) | Track game development, review footage and send playtest feedback to your agent. | 0.1.0-beta.19 |
| [Make No Mistakes](skills/make-no-mistakes/README.md) | Choose focused checks, regression tests or independent code reviewers. | 0.1.0-beta.2 |

### Make No Mistakes

*Because apparently you have to tell it.*

The name comes from [xQc’s “Make no mistakes” vibe coding clip](https://www.youtube.com/watch?v=sOTJA_XfWUA). The streamer was building a Roblox game with Claude Code. We took him literally and turned the meme into a code review skill for Codex and Claude Code.

> Bro, make no mistakes. Fix the volume slider so mute survives a restart.

One skill, three modes. **Make no mistakes** checks the fix and nearby behavior. **Seriously, make no mistakes** adds edge cases and regression tests. **Bro, make no mistakes** adds two independent reviewers when available. [See examples and installation instructions](skills/make-no-mistakes/README.md).

### Game Dashboard

**[Try the live demo](https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/)** · **[Download the beta ZIP](https://github.com/No-Half-Measures/No-Half-Measures-Stack/releases/download/game-dashboard-v0.1.0-beta.19/game-dashboard-0.1.0-beta.19.zip)**

Send a task to **T3 Code**, **Codex**, **Claude Code**, **Cursor**, **Grok Build** or **Antigravity** from the installed dashboard. [See how it works](#send-a-task-to-your-agent).

See what your agent is working on, what’s blocked, and what needs your playtest. In Drift Ridge, compare the morning and dusk screenshots, then open the rider visibility task to mark the exact frame where the helmet disappears.

<a href="https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/game-dashboard/images/board.png">
    <img src="docs/game-dashboard/images/tour.gif" alt="Open the Drift Ridge demo. Tour the work board, playtests, timestamped feedback, bugs, before-and-after comparison, milestones and game health.">
  </picture>
</a>

[View a still screenshot](docs/game-dashboard/images/board.png)

**[Feature tour](skills/game-dashboard/README.md#try-the-demo)** · **[Installation](skills/game-dashboard/README.md#install-with-your-agent)** · **[Demo file](docs/game-dashboard/index.html)**

To try it offline, open `docs/game-dashboard/index.html` in your browser. On GitHub, select **Download raw file** first. The sample game, clip and screenshots are included. Reload to reset your changes.

### Send a task to your agent

Open `.game-dashboard/Open dashboard.cmd` in a trusted game project. Choose a task or bug and expand **Agent sessions**.

- For **T3 Code**, select **Start T3 thread** to use the project's default provider and model.
- For **Codex**, **Claude Code**, **Cursor**, **Grok Build** or **Antigravity**, choose the agent under **CLI agents** and select **Start session**.

The agent gets the task link and ID, with instructions to check the description, feedback and linked media. Open the session badge to follow progress and answer supported questions. Handle permission prompts in the agent’s own app.

#### T3 Code

Start a thread for the checkpoint task, answer the agent’s question about where to move it, then select the status badge to open the linked thread in T3 Code.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/game-dashboard/images/t3-thread.png">
  <img src="docs/game-dashboard/images/t3-thread.gif" alt="Simulated T3 Code thread. The developer starts a thread, sees Waiting for you, chooses After the landing and gets confirmation that the answer was delivered.">
</picture>

[View the T3 Code question as a still image](docs/game-dashboard/images/t3-thread.png)

#### Codex, Claude Code, Cursor, Grok Build and Antigravity

Choose a CLI agent and start a session. For Cursor, install and sign in to `cursor-agent`. For [Grok Build](https://github.com/xai-org/grok-build#installing-the-released-binary), use `grok`. This example shows Claude Code working on a helmet visibility bug.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/game-dashboard/images/agent-session.png">
  <img src="docs/game-dashboard/images/agent-session.gif" alt="Simulated Claude Code session. A developer opens a helmet visibility bug, starts a session, chooses a pale outline and reads what to test at the jump.">
</picture>

[View the session controls as a still image](docs/game-dashboard/images/agent-session.png)

Both examples use simulated sessions. Live sessions require the corresponding local CLI and sign-in, and may incur charges. The browser demo cannot start sessions.

## Command-line setup

Agents with terminal access can use the included installer from a fresh checkout with Python 3.9 or newer. Listing is read-only. These examples show how to list skills and install a selected skill for Codex.

```sh
python -B install.py list --codex
python -B install.py install game-dashboard --codex
```

For another compatible agent, replace `--codex` with `--dest "/path/to/skills"`. Pass multiple selected names separated by spaces. The installer downloads only selected releases, checks their SHA-256 against the catalog and verifies the files before installation. Existing folders are skipped by `install`. No global agent instructions or projects are changed.

Use a fresh checkout so the local catalog is current. If the list shows an available update and you want it, run `python -B install.py update game-dashboard --codex` with the chosen skill names. This preserves update preferences and creates a rollback backup. Local edits block replacement. Older installations without readable Stack version metadata are marked **version unknown** and left untouched.

## Skill updates

Stack skills check for updates when used, at most once a day. Each installation has its own preferences and backup. Game Dashboard includes **Skill updates** in the local launcher. Older versions need a one-time upgrade to get the updater.

See [how updates work](skills/game-dashboard/README.md#skill-updates) or [add update support to another skill](shared/README.md).

## Repository guide

- [skills/](skills/) contains one installable folder per skill.
- [docs/](docs/) contains the demo catalog and screenshots.
- [examples/](examples/) contains the sample media and the demo generator.

Run `python package.py game-dashboard` or `python package.py make-no-mistakes` to build a standalone ZIP under `dist/`. Run `python examples/build_demo.py` to rebuild the Game Dashboard demo and `python -m unittest discover -s tests` to check the release.

[MIT license](LICENSE)
