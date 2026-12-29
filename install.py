"""List Stack releases or install explicitly selected skills. Python 3.9+."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile

from shared import stack_update as stack


def catalog():
    entries = json.loads(Path(__file__).with_name("manifest.json").read_bytes())["skills"]
    for slug, entry in entries.items():
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or re.fullmatch(
                r"con|prn|aux|nul|com[0-9]|lpt[0-9]", slug):
            raise ValueError("Invalid skill name")
        stack.version(entry["version"])
        if (entry["url"] != stack.release_url(slug, entry["version"])
                or not re.fullmatch("[0-9a-f]{64}", entry["sha256"])
                or not all(isinstance(entry[k], str) and entry[k].strip() for k in ("title","description"))):
            raise ValueError("Invalid catalog entry for " + slug)
    return entries


def existing(path):
    if path.is_symlink():
        return "occupied"
    if not path.exists():
        return "available"
    if not path.is_dir() or path.resolve() != path or not (path / "SKILL.md").is_file():
        return "occupied"
    return "already installed"


def menu(entries, dest=None):
    return [dict(slug=slug, title=e["title"], description=e["description"], version=e["version"],
                 status=existing(dest / slug) if dest else "unchecked")
            for slug, e in entries.items()]


def install(entries, selected, dest):
    names = list(dict.fromkeys(selected))
    if not names or any(name not in entries for name in names):
        raise ValueError("Select one or more exact skill slugs from the catalog.")
    results = []
    for slug in names:
        target = dest / slug
        entry = entries[slug]
        result = dict(slug=slug, path=str(target))
        results.append(result)
        try:
            status = existing(target)
            if status != "available":
                result.update(status=status)
                continue
            raw = stack.fetch(entry["url"], stack.LIMIT)
            if stack.sha(raw) != entry["sha256"]:
                raise ValueError("Release checksum mismatch")
            dest.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest, prefix=".stack-install-") as tmp:
                stage = Path(tmp) / slug
                stack.unpack(raw, stage, slug, entry["version"])
                if existing(target) != "available":
                    raise FileExistsError("Destination changed during installation")
                stage.rename(target)
            result.update(status="installed", version=entry["version"])
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
            result.update(status="failed", error=str(exc))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["list","install"], default="list")
    parser.add_argument("skills", nargs="*", help="Selected catalog slugs")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--codex", action="store_true", help="Use CODEX_HOME/skills or ~/.codex/skills")
    target.add_argument("--dest", type=Path, help="Your agent's skills directory")
    args = parser.parse_args()
    dest = args.dest
    if args.codex:
        dest = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "skills"
    if dest:
        dest = dest.expanduser().resolve()
    try:
        entries = catalog()
        if args.action == "list":
            if args.skills:
                parser.error("Use install to specify skills.")
            print(json.dumps(menu(entries, dest), indent=2))
            return 0
        if not dest:
            parser.error("Choose --codex or --dest for installation.")
        results = install(entries, args.skills, dest)
        print(json.dumps(results, indent=2))
        return int(any(r["status"] in ("failed","occupied") for r in results))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
