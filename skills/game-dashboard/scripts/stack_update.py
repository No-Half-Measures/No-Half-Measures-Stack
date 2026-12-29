"""Shared No Half Measures Stack updater. Python 3.9+, standard library only."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
import urllib.request
import zipfile
from contextlib import contextmanager

REPO = "No-Half-Measures/No-Half-Measures-Stack"
MANIFEST = "https://raw.githubusercontent.com/" + REPO + "/main/manifest.json"
MODES = ("notify", "automatic", "manual")
DAY = 86400
LIMIT = 32 * 1024 * 1024
ROOT = Path(__file__).resolve().parents[1]


def sha(content):
    return hashlib.sha256(content).hexdigest()


def version(value):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-(alpha|beta|rc)\.(\d+))?", value)
    if not match:
        raise ValueError("Invalid Stack version")
    major, minor, patch, stage, number = match.groups()
    return int(major), int(minor), int(patch), ("alpha","beta","rc",None).index(stage), int(number or 0)


def release_url(name, value):
    return f"https://github.com/{REPO}/releases/download/{name}-v{value}/{name}-{value}.zip"


def fetch(url, limit):
    with urllib.request.urlopen(url, timeout=5) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Expected HTTPS")
        content = response.read(limit + 1)
        if len(content) > limit:
            raise ValueError("Download exceeds size limit")
        return content


def metadata(root):
    data = json.loads((root / "stack.json").read_bytes())
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", data["name"]):
        raise ValueError("Invalid Stack skill")
    version(data["version"])
    return data


def fingerprint(path):
    raw = path.read_bytes()
    if path.suffix in (".py", ".css", ".js", ".html", ".md", ".yaml", ".json") or path.name == "LICENSE":
        raw = raw.replace(b"\r\n", b"\n")
    return sha(raw)


def verify(root, info):
    expected = info["files"]
    required = {"SKILL.md", "scripts/stack_update.py"}
    if not required <= set(expected):
        raise ValueError("Incomplete skill metadata")
    found = set()
    folders = {str(p).replace("\\","/") for f in expected for p in Path(f).parents}
    for path in root.rglob("*"):
        key = path.relative_to(root).as_posix()
        if path.is_symlink() or path.resolve() != path:
            raise ValueError("Linked files prevent an update")
        if path.is_dir():
            if key not in folders and path.name != "__pycache__":
                raise ValueError("Extra folder in skill. Back up local changes before updating.")
            continue
        if path.parent.name == "__pycache__" and path.suffix == ".pyc":
            continue
        if key == "stack.json":
            continue
        if key not in expected or not path.is_file() or fingerprint(path) not in expected[key]:
            raise ValueError("Local changes detected in " + key + ". Update manually to preserve them.")
        found.add(key)
    if found != set(expected):
        raise ValueError("Missing skill files. Update manually to preserve local changes.")


def unpack(raw, stage, name, target):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        files = archive.infolist()
        if len(files) > 2000 or sum(f.file_size for f in files) > LIMIT * 3:
            raise ValueError("Oversized release")
        for entry in files:
            parts = entry.filename.split("/")
            if len(parts) < 2 or parts[0] != name or any(
                not re.fullmatch(r"[A-Za-z0-9_.-]+", s) or s.endswith(".") or
                s.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(10)),
                                          *(f"LPT{i}" for i in range(10))}
                for s in parts[1:]
            ) or (entry.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Unexpected archive path")
            dest = stage.joinpath(*parts[1:])
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as output:
                output.write(archive.read(entry))
    info = metadata(stage)
    if info["name"] != name or info["version"] != target:
        raise ValueError("Release identity mismatch")
    verify(stage, info)


def atomic(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    os.replace(tmp.name, path)


@contextmanager
def exclusive(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def install(root, info, raw, target, state_dir):
    if (root / ".git").exists() or (root.parent.parent / ".git").exists() and (root.parent.parent / "manifest.json").exists():
        raise ValueError("Use Git to update a Stack checkout.")
    verify(root, info)
    with tempfile.TemporaryDirectory(dir=root.parent, prefix=".stack-") as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        unpack(raw, stage, info["name"], target)
        backup = io.BytesIO()
        with zipfile.ZipFile(backup, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for key in ["stack.json", *info["files"]]:
                archive.write(root / key, info["name"] + "/" + key)
        content = backup.getvalue()
        backup_path = state_dir / (sha(content) + ".zip")
        atomic(backup_path, content)
        verify(root, info)
        # Keep the original outside temporary cleanup if even the restore rename fails.
        old = root.parent / (Path(tmp).name + "-previous")
        root.rename(old)
        try:
            stage.rename(root)
        except BaseException:
            old.rename(root)
            raise
        shutil.rmtree(old, ignore_errors=True)
    return {"version": info["version"], "sha256": backup_path.stem}


def state_folder(root):
    base = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_STATE_HOME") or Path.home()/".local"/"state")
    return base / "NoHalfMeasuresStack" / sha(os.fsencode(str(root)))[:24]


def run(action="poll", mode=None, root=ROOT):
    folder = state_folder(root)
    path = folder / "settings.json"
    with exclusive(folder):
        info = metadata(root)
        current, name = info["version"], info["name"]
        state = json.loads(path.read_bytes()) if path.exists() else {"mode": "notify"}
        now = int(time.time())
        if action == "mode":
            if mode not in MODES:
                raise ValueError("Choose notify, automatic or manual")
            state["mode"] = mode
        elif action == "later":
            state["later"] = now + DAY
        elif action not in ("poll","check","install","rollback","status"):
            raise ValueError("Unknown update action")
        policy = state["mode"]
        due = not 0 <= now - state.get("checked", 0) < DAY
        private = action == "poll" and (policy == "manual" or os.environ.get("NHMS_OFFLINE") == "1")
        message = ""
        rollback = action == "rollback"
        if rollback:
            saved = state.get("backup")
            if not saved or not re.fullmatch("[a-f0-9]{64}", saved["sha256"]):
                raise ValueError("No backup available")
            raw = (folder / (saved["sha256"] + ".zip")).read_bytes()
            if sha(raw) != saved["sha256"]:
                raise ValueError("Backup checksum mismatch")
            state["backup"] = install(root, info, raw, saved["version"], folder)
            current = saved["version"]
            state["mode"] = policy = "manual"
            state.pop("error", None)
            message = "Backup restored. Updates are now manual. Restart the launcher."
        if action in ("check","install") or (action == "poll" and not private and due):
            state["checked"] = now
            state.pop("error", None)
            try:
                entry = json.loads(fetch(MANIFEST, 512*1024))["skills"][name]
                latest = entry["version"]
                version(latest)
                if entry["url"] != release_url(name, latest) or not re.fullmatch("[a-f0-9]{64}", entry["sha256"]):
                    raise ValueError("Invalid GitHub release metadata")
                state["release"] = entry
                if action != "poll":
                    state.pop("later", None)
            except Exception:
                state["error"] = "Could not verify the GitHub manifest. Check your connection and try again."
            atomic(path, json.dumps(state).encode())
            if not state.get("error") and version(latest) > version(current) and (
                    action == "install" or (policy == "automatic" and action == "poll")):
                try:
                    raw = fetch(entry["url"], LIMIT)
                    if sha(raw) != entry["sha256"]:
                        raise ValueError("Release checksum mismatch")
                    state["backup"] = install(root, info, raw, latest, folder)
                    current = latest
                    message = "Update installed. Restart the launcher to use the new version."
                except (ValueError, OSError, zipfile.BadZipFile) as exc:
                    state["error"] = "Update paused. " + str(exc)
        if action != "status":
            atomic(path, json.dumps(state).encode())
        release = state.get("release", {})
        available = version(release.get("version", current)) > version(current)
        return dict(current=current, mode=policy, available=available, latest=release.get("version"),
                    notes=release.get("notes",""), backup=bool(state.get("backup")),
                    notify=available and not private and policy!="manual" and state.get("later",0)<=now,
                    message=message or state.get("error",""), error=bool(state.get("error")) and not rollback,
                    checked=state.get("checked"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=("status","check","poll","install","later","mode","rollback"))
    parser.add_argument("mode",nargs="?",choices=MODES)
    args = parser.parse_args()
    try:
        result = run(args.action, args.mode)
        print(json.dumps(result))
        sys.exit(int(result["error"]))
    except Exception as exc:
        parser.exit(1, str(exc)+"\n")
