"""Build a standalone Stack ZIP. Use --publish-metadata when preparing a release."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from shared.stack_update import fingerprint, release_url, sha, version

ROOT = Path(__file__).resolve().parent
SKILLS = {
    "make-no-mistakes": {
        "title": "Make No Mistakes",
        "description": "Verify code changes with focused checks, regression tests or independent reviewers.",
        "version": "0.1.0-beta.2",
        "notes": "The README links to the xQc vibe coding clip that inspired Make No Mistakes. All three modes work as before.",
        "files": ("SKILL.md", "agents/openai.yaml"),
    },
    "game-dashboard": {
        "title": "Game Dashboard",
        "description": "Track game tasks and bugs, review screenshots and clips, and send playtest feedback to your agent.",
        "version": "0.1.0-beta.16",
        "notes": "Link tasks to verified Cursor and Grok Build sessions automatically. Choose which dashboard sections to show per project.",
        "files": ("SKILL.md", "agents/openai.yaml",
                  "references/themes.md", "references/video.md", "references/agent-sessions.md",
                  "assets/board.html", "assets/studio.css",
                  "assets/studio.js", "scripts/board.py", "scripts/studio.py",
                  "scripts/agents.py", "scripts/t3bridge.py"),
    },
}


def build(name="game-dashboard", publish=False):
    spec = SKILLS[name]
    value = spec["version"]
    version(value)
    skill = ROOT / "skills" / name
    archive = ROOT / "dist" / f"{name}-{value}.zip"
    archive.parent.mkdir(exist_ok=True)
    files, hashes = {}, {}
    for key in (*spec["files"], "scripts/stack_update.py", "README.md", "LICENSE"):
        source = skill / key
        if key == "LICENSE":
            source = ROOT / key
        if key == "scripts/stack_update.py":
            source = ROOT / "shared" / "stack_update.py"
        if source.resolve() != source:
            raise ValueError("Unexpected link in release files")
        raw = source.read_bytes()
        if key == "README.md" and b"<!-- repository-tour -->" in raw:
            before, tour = raw.decode("utf-8-sig").split("<!-- repository-tour -->")
            _, after = tour.split("<!-- /repository-tour -->")
            raw = (before + after.lstrip()).replace("(../../LICENSE)", "(LICENSE)").encode()
        if source.suffix in (".py",".css",".js",".html",".md",".yaml",".json") or key == "LICENSE":
            raw = raw.replace(b"\r\n", b"\n")
        files[key] = raw
        hashes[key] = sorted({fingerprint(source),sha(raw)})
    files["stack.json"] = (json.dumps(dict(name=name, version=value, files=hashes),indent=2)+"\n").encode()
    if publish:
        for key in ("scripts/stack_update.py","stack.json","LICENSE"):
            dest = skill / key
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(files[key])
    with ZipFile(archive,"w") as output:
        for key, raw in files.items():
            info = ZipInfo(name+"/"+key)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, raw, compress_type=ZIP_DEFLATED)
    if publish:
        path = ROOT / "manifest.json"
        manifest = json.loads(path.read_bytes()) if path.exists() else {"skills":{}}
        manifest["skills"][name] = dict(title=spec["title"], description=spec["description"],
                                       version=value, notes=spec["notes"], url=release_url(name,value),
                                       sha256=sha(archive.read_bytes()))
        path.write_bytes((json.dumps(manifest,indent=2)+"\n").encode())
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?", choices=SKILLS, default="game-dashboard")
    parser.add_argument("--publish-metadata",action="store_true")
    args = parser.parse_args()
    print(build(args.name,args.publish_metadata))
