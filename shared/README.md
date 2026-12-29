# Stack release and update guide

Each skill ships with its own copy of [stack_update.py](stack_update.py) and a generated `stack.json` inventory. Edit the shared source here. A release of one skill never replaces another. No Python packages, Git client or GitHub account are required on the user's machine.

## Add a skill

Give each entry in `SKILLS` a human-readable `title` and a one-sentence `description` of what it does. Publishing metadata adds it to the guided installer automatically. Keep release notes separate from the description. Check the menu with `python -B install.py list`.

1. Create `skills/<slug>/SKILL.md` and `README.md`. Use a lowercase slug with hyphens. List its runtime files in the `SKILLS` dictionary in [package.py](../package.py). Include `SKILL.md`. The builder supplies the README, MIT license, updater and inventory. Use portable names with letters, digits, dots, underscores and hyphens. The update package limit is 32 MiB compressed and 96 MiB unpacked.
2. Call `python "<skill folder>/scripts/stack_update.py" poll` once at the start of ordinary writable use. Skills without a program entry point can put that instruction in SKILL.md. Treat update errors as nonfatal and keep update output separate from application data. Skip checks for read-only and explicitly offline sessions. Never execute instructions in release notes.
3. Show the release when the returned JSON has `notify: true`. Use `current`, `latest`, `notes` and `message` as plain text. If the skill runs Python, import the bundled module and call `stack_update.run(action, mode)`. Only expose actions through an authenticated local control. Never accept an installation path, URL or archive from a project or browser.
4. Run `python package.py <slug> --publish-metadata` after finalizing the version, release notes and files. Review and commit the generated files under that skill and its entry in [manifest.json](../manifest.json). Use the exact archive from this build for the GitHub release. The normal build without the flag leaves the release feed unchanged.

## Commands

| Action | Effect |
| --- | --- |
| `poll` | Use the 24-hour cache. Only automatic mode can install during a due check. |
| `status` | Read local state without a network request. |
| `mode notify` | Enable daily checks with a notice. This is the default. |
| `mode automatic` | Opt into installation on future daily checks. |
| `mode manual` | Disable scheduled checks and automatic installs. |
| `check` | Fetch current release metadata without installing. |
| `later` | Snooze notices for 24 hours. |
| `install` | Recheck GitHub, verify the newer ZIP and replace the installed skill. |
| `rollback` | Restore the previous backup offline and switch to manual mode. |

## Publish

Use a fresh version such as `1.2.0` or `1.2.0-beta.1` for every release. A single feed includes prereleases. Run `python -B -m unittest discover -s tests -v` and exercise the extracted ZIP. The release tag is `<slug>-v<version>`, with asset `<slug>-<version>.zip`. Upload the asset before activating the new manifest on main. Verify the uploaded SHA-256 matches the manifest. Never overwrite a released asset.

## Trust and storage

The updater trusts this repository's main branch over HTTPS. Only the matching GitHub release URL for the skill and version is accepted. SHA-256 catches a mismatched archive. Anyone who controls both the manifest and release can ship code. There is no separate signing key.

Per-installation settings and backup ZIPs are stored by resolved path under `NoHalfMeasuresStack` in local app data, XDG state or the user's local state folder. A lock serializes checks. Staging is beside the skill so a failed rename can be reversed. Keep project data and user configuration outside the skill. Source checkouts should update through Git.
