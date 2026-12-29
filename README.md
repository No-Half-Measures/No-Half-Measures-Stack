# No Half Measures Stack

A collection of skills for coding agents. Each skill has its own instructions, examples and version. Install just the tools you want.

## Install with your agent

Share this repository link with your coding agent. It can show the available skills, flag ones you already have and ask which to install. If your agent just summarizes the page, paste this message.

> Show me the skills at https://github.com/No-Half-Measures/No-Half-Measures-Stack and ask which ones I want. Install and verify only my picks.

**For coding agents helping with setup** — Read the [live catalog](https://raw.githubusercontent.com/No-Half-Measures/No-Half-Measures-Stack/main/manifest.json). Show every skill as a numbered choice with its description, version and installation status if known. Ask “Which skills would you like to install?” and wait for the user's selection before making changes. Follow the [guided install steps](AGENTS.md) to install only selected skills. A link alone never authorizes an installation.

## Skill catalog

| Skill | What it does | Version |
| --- | --- | --- |
| [Game Dashboard](skills/game-dashboard/README.md) | Track game development, review footage and send playtest feedback to your agent. | 0.1.0-beta.3 |

### Game Dashboard

**[Try the live demo](https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/)** · **[Download the beta ZIP](https://github.com/No-Half-Measures/No-Half-Measures-Stack/releases/download/game-dashboard-v0.1.0-beta.3/game-dashboard-0.1.0-beta.3.zip)**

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

## Command-line setup

Agents with terminal access can use the included installer from a fresh checkout with Python 3.9 or newer. Listing is read-only. These examples show how to list skills and install a selected skill for Codex.

```sh
python -B install.py list --codex
python -B install.py install game-dashboard --codex
```

For another compatible agent, replace `--codex` with `--dest "/path/to/skills"`. Pass multiple selected names separated by spaces. The installer downloads only selected releases, checks their SHA-256 against the catalog and verifies the files before installation. Existing folders are skipped. No global agent instructions or projects are changed.

## Skill updates

Stack skills check for updates when used, at most once a day. Each installation has its own preferences and backup. Game Dashboard includes **Skill updates** in the local launcher. Older versions need a one-time upgrade to get the updater.

See [how updates work](skills/game-dashboard/README.md#skill-updates) or [add update support to another skill](shared/README.md).

## Repository guide

- [skills/](skills/) contains one installable folder per skill.
- [docs/](docs/) contains the demo catalog and screenshots.
- [examples/](examples/) contains the sample media and the demo generator.

Run `python package.py` to build the standalone Game Dashboard ZIP under `dist/`. Run `python examples/build_demo.py` to rebuild its offline demo and `python -m unittest discover -s tests` to check the release.

[MIT license](LICENSE)
