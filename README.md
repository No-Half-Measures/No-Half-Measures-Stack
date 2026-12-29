# No Half Measures Stack

A collection of skills for coding agents. Each skill has its own instructions, examples and version. Install just the tools you want.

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

## Install with your agent

Paste this prompt into your coding agent.

> Install only Game Dashboard from `skills/game-dashboard` in https://github.com/No-Half-Measures/No-Half-Measures-Stack. Follow its README, preserve my existing instructions and verify the installation without launching any paid sessions.

## Skill updates

Stack skills check for updates when used, at most once a day. Each installation has its own preferences and backup. Game Dashboard includes **Skill updates** in the local launcher. Older versions need a one-time upgrade to get the updater.

See [how updates work](skills/game-dashboard/README.md#skill-updates) or [add update support to another skill](shared/README.md).

## Repository guide

- [skills/](skills/) contains one installable folder per skill.
- [docs/](docs/) contains the demo catalog and screenshots.
- [examples/](examples/) contains the sample media and the demo generator.

Run `python package.py` to build the standalone Game Dashboard ZIP under `dist/`. Run `python examples/build_demo.py` to rebuild its offline demo and `python -m unittest discover -s tests` to check the release.

[MIT license](LICENSE)
