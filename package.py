"""Build a beta ZIP from the public file list. Run from any directory."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "game-dashboard"
FILES = ("SKILL.md", "agents/openai.yaml", "assets/board.html", "assets/studio.css",
         "assets/studio.js", "scripts/board.py", "scripts/studio.py",
         "scripts/agents.py", "scripts/t3bridge.py")
ARCHIVE = ROOT / "dist" / "game-dashboard-0.1.0-beta.2.zip"


def build():
    ARCHIVE.parent.mkdir(exist_ok=True)
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED) as output:
        for name in (*FILES, "README.md", "LICENSE"):
            source = (ROOT if name == "LICENSE" else SKILL) / name
            if source.resolve() != source:
                raise ValueError("Unexpected link in release files")
            if name == "README.md":
                # The offline skill ships without repository demo media.
                text = source.read_text(encoding="utf-8-sig")
                before, tour = text.split("<!-- repository-tour -->")
                _, after = tour.split("<!-- /repository-tour -->")
                text = (before + after.lstrip()).replace("(../../LICENSE)", "(LICENSE)")
                output.writestr("game-dashboard/README.md", text)
            else:
                output.write(source, "game-dashboard/" + name)
    return ARCHIVE


if __name__ == "__main__":
    print(build())

