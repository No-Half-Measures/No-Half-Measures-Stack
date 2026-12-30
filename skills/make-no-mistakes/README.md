# Make No Mistakes

*Because apparently you have to tell it.*

## From xQc’s vibe coding stream to a code review skill

While building a Roblox game with Claude Code, streamer xQc gave the AI [one simple instruction](https://www.youtube.com/watch?v=sOTJA_XfWUA) — “Make no mistakes.”

We took the meme literally. Say it to Codex or Claude Code with this skill installed, and your agent checks the fix, looks for regressions and tells you what it couldn’t verify. Add “bro” and you can get two more reviewers in on the joke.

## Choose a mode

Add one of these phrases to a coding request. Each level includes the checks above it.

| Mode | Example request | What the agent checks |
| --- | --- | --- |
| Standard | Make no mistakes. Fix mute resetting on restart. | Reproduce the reset, restart with volume at zero, check a normal volume and review the diff. |
| Seriously | Seriously, make no mistakes. Fix mute resetting on restart. | Check missing settings and older saves, add a regression test and run the settings suite. |
| Bro | Bro, make no mistakes. Fix mute resetting on restart. | Ask one reviewer to challenge the fix and another to look for regressions and missing tests. Verify their findings. |

Bro can use more time and tokens. If the agent cannot delegate, it performs the remaining reviews itself and tells you which checks were independent. Every mode reports what the agent verified and what remains untested. Passing checks cannot guarantee bug-free code.

For a read-only review, try “Seriously, make no mistakes. Review the settings diff without editing files.”

## Install

From a Stack checkout with Python 3.9 or later, run `python -B install.py install make-no-mistakes --codex` for a published release. For another compatible agent, replace `--codex` with `--dest "/path/to/skills"`. For an offline install, extract the ZIP into the skills directory so that `make-no-mistakes/SKILL.md` sits one level below it.

Start a new session. In Codex, try `$make-no-mistakes seriously-make-no-mistakes review my diff`. Only `$make-no-mistakes` is a skill name. The mode phrases also work with spaces. See the [full instructions](SKILL.md).

## Updates

The installed skill checks GitHub at most daily during ordinary writable use. Notifications are the default. From the installed folder, run `python -B scripts/stack_update.py mode manual` to disable scheduled checks or `python -B scripts/stack_update.py check` to check on demand.
