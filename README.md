# No Half Measures Stack

A collection of skills for coding agents. Each skill has its own instructions, examples and version. Install just the tools you want.

## Skill catalog

| Skill | What it does | Version |
| --- | --- | --- |
| [Game Dashboard](skills/game-dashboard/README.md) | Track game development, review footage and send playtest feedback to your agent. | 0.1.0-beta.1 |

### Game Dashboard

**[Try the live demo](https://no-half-measures.github.io/No-Half-Measures-Stack/game-dashboard/)** · **[Download the beta ZIP](https://github.com/No-Half-Measures/No-Half-Measures-Stack/releases/download/game-dashboard-v0.1.0-beta.1/game-dashboard-0.1.0-beta.1.zip)**

Ask your agent to fix a jump and record a test run. Pause the clip, circle the frame where the rider disappears, and send the note back on the same task. Your next session can pick up the bug with its exact timestamp.

[![Drift Ridge playtest paused on a marked frame with a timestamped note](docs/game-dashboard/images/video.png)](skills/game-dashboard/README.md)

**[Feature tour](skills/game-dashboard/README.md#try-the-demo)** · **[Installation](skills/game-dashboard/README.md#install-with-your-agent)** · **[Demo file](docs/game-dashboard/index.html)**

To try it offline, open `docs/game-dashboard/index.html` in your browser. On GitHub, select **Download raw file** first. The sample game, clip and screenshots are included. Reload to reset your changes.

## Install with your agent

Paste this prompt into your coding agent.

> Install only Game Dashboard from `skills/game-dashboard` in https://github.com/No-Half-Measures/No-Half-Measures-Stack. Follow its README, preserve my existing instructions and verify the installation without launching any paid sessions.

## Repository guide

- [skills/](skills/) contains one installable folder per skill.
- [docs/](docs/) contains the demo catalog and screenshots.
- [examples/](examples/) contains the sample media and the demo generator.

Run `python package.py` to build the standalone Game Dashboard ZIP under `dist/`. Run `python examples/build_demo.py` to rebuild its offline demo and `python -m unittest discover -s tests` to check the release.

[MIT license](LICENSE)
