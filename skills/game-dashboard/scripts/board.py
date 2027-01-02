"""Manage a game project's local dashboard with Python 3.9+."""
import hashlib
import http.client
import errno
import argparse
import base64
import io
import datetime
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import uuid
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets
import threading
import t3bridge
import agents
import studio
import stack_update
import mimetypes
import subprocess


def save(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf8") as f:
        f.write(content)
    os.replace(f.name, path)


def protect_local_data(root):
    """Keep the whole generated folder private, including future media and SQLite sidecars."""
    path = root / ".gitignore"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise SystemExit("Expected a regular .game-dashboard/.gitignore file")
    previous = path.read_bytes() if path.exists() else b""
    if previous.splitlines()[-1:] == [b"*"]:
        return
    # Preserve any existing rules, including their encoding and line endings.
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as stream:
        stream.write(previous)
        if previous and not previous.endswith(b"\n"):
            stream.write(b"\n")
        stream.write(b"# Local Game Dashboard data, media and agent sessions\n*\n")
    os.replace(stream.name, path)


RESULTS = ("Passed", "Problem", "Blocked", "Comment")


MAX_BYTES = 8 * 1024 * 1024
MAX_REQUEST = 120 * 1024 * 1024


CLIP_LIMIT = 100 * 1024 * 1024
CLIP_PATH = r"clips/[a-f0-9]{32}\.(?:mp4|webm)"


def clip_path(root,src):
    if not isinstance(src,str) or not re.fullmatch(CLIP_PATH,src):
        raise ValueError("Invalid video reference")
    path = root/src
    if path.is_symlink() or path.resolve().parent != root/"clips":
        raise ValueError("Expected a local clip")
    return path


def check_clip(path):
    if not path.is_file() or not 0 < path.stat().st_size <= CLIP_LIMIT:
        raise ValueError("Missing or oversized video")
    with path.open("rb") as f:
        magic=f.read(12)
    if (magic[4:8]!=b"ftyp" if path.suffix==".mp4" else magic[:4]!=b"\x1aE\xdf\xa3"):
        raise ValueError("Expected MP4 or WebM")
    if shutil.which("ffprobe"):
        try:
            out=subprocess.run(["ffprobe","-v","error","-protocol_whitelist","file",
                "-f","mov" if path.suffix==".mp4" else "matroska","-select_streams","V:0",
                "-show_entries","stream=width,height","-of","json",str(path)],
                capture_output=True,check=True,timeout=20)
            if not any(v.get("width") and v.get("height") for v in json.loads(out.stdout)["streams"]):
                raise ValueError("Missing video stream")
        except (subprocess.SubprocessError,KeyError) as exc:
            raise ValueError("Unreadable video") from exc


def clips(root,entry):
    paths=entry.get("clips",[])
    if not isinstance(paths,list) or len(paths)>2:
        raise ValueError("Up to two videos per report")
    for src in paths:
        check_clip(clip_path(root,src))
    return paths


def save_clip(root,stream,size,ext):
    if not 0<size<=CLIP_LIMIT or ext not in (".mp4",".webm"):
        raise ValueError("Use MP4 or WebM up to 100 MiB")
    src="clips/"+uuid.uuid4().hex+ext
    path=clip_path(root,src)
    path.parent.mkdir(exist_ok=True)
    with path.open("xb") as out:
        try:
            while size:
                chunk=stream.read(min(size,1024*1024))
                if not chunk:
                    raise ValueError("Incomplete upload")
                out.write(chunk)
                size-=len(chunk)
            out.close()
            check_clip(path)
        except Exception:
            out.close()
            path.unlink(missing_ok=True)
            raise
    return src


def clip_poster(root,src):
    """Make a small local preview when possible. The browser can also seek a frame."""
    if not shutil.which("ffmpeg"):
        return None
    folder=root/"screenshots"
    if folder.is_symlink() or folder.resolve().parent!=root.resolve():
        return None
    target=folder/(uuid.uuid4().hex+".jpg")
    try:
        folder.mkdir(exist_ok=True)
        path=clip_path(root,src)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file",
            "-f","mov" if path.suffix==".mp4" else "matroska","-i",str(path),
            "-map","0:V:0","-frames:v","1","-vf","scale=320:180:force_original_aspect_ratio=decrease,thumbnail=12",
            "-q:v","4","-n",str(target)],check=True,timeout=20,capture_output=True)
        if target.is_file() and target.stat().st_size:
            return target.relative_to(root).as_posix()
    except (OSError,subprocess.SubprocessError):
        pass
    target.unlink(missing_ok=True)
    return None


def images(entry):
    files = entry.get("images", [])
    if not isinstance(files,list) or len(files)>4:
        raise ValueError("Up to four screenshots")
    decoded = []
    for src in files:
        if not isinstance(src,str) or not src.startswith("data:image/") or "," not in src:
            raise ValueError("Invalid screenshot")
        raw = base64.b64decode(src.split(",",1)[1],validate=True)
        if not 0 < len(raw) <= MAX_BYTES:
            raise ValueError("Screenshot exceeds 8 MiB")
        try:
            from PIL import Image
            with Image.open(io.BytesIO(raw),formats=["PNG","JPEG","WEBP"]) as im:
                if im.width * im.height > 36000000 or getattr(im,"n_frames",1)!=1:
                    raise ValueError("Use a still image up to 36 megapixels")
                ext = {"JPEG":"jpg","WEBP":"webp","PNG":"png"}[im.format]
                im.load()
        except ImportError as exc:
            raise ValueError("Install Pillow to import screenshots") from exc
        except Exception as exc:
            raise ValueError("Use valid PNG, JPEG or WebP screenshots up to 36 megapixels") from exc
        decoded.append((ext,raw))
    originals = entry.get("originals", [])
    if not isinstance(originals,list) or (originals and len(originals)!=len(files)):
        raise ValueError("Invalid original image list")
    for i,src in enumerate(originals):
        if src is not None:
            ext,raw = images({"images":[src]})[0]
            decoded.append((ext,raw))
    return decoded


def attachments(root,entry,mid):
    files = images(entry)
    if not files:
        return [], []
    folder = root / "screenshots"
    if folder.is_symlink() or folder.resolve().parent != root.resolve():
        raise ValueError("Use a local screenshots directory")
    folder.mkdir(exist_ok=True)
    paths = []
    for i,(ext,raw) in enumerate(files):
        path = folder / f"{mid}-{i}.{ext}"
        if path.is_symlink():
            raise ValueError("Invalid screenshot path")
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            f.write(raw)
        os.replace(f.name,path)
        paths.append("screenshots/"+path.name)
    count = len(entry["images"])
    extra = iter(paths[count:])
    originals = [next(extra) if src else None for src in entry.get("originals",[])]
    return paths[:count], originals


def add_photos(data,key,paths,now,caption,originals):
    data["shots"][:0] = [dict(src=src,id=key,updated=now,caption=caption,original=originals[i] if originals else None) for i,src in enumerate(paths)]


def video_notes(entry, root=None, mid=None):
    notes = entry.get("videoNotes", [])
    if not isinstance(notes,list) or len(notes)>16:
        raise ValueError("Too many clip notes")
    result=[]
    for i,note in enumerate(notes):
        if not isinstance(note,dict):
            raise ValueError("Invalid clip note")
        idx,ms,text=note["clipIndex"],note["ms"],note["comment"]
        if (type(idx) is not int or not 0<=idx<len(entry["clips"]) or
            type(ms) is not int or not 0<=ms<=604800000 or
            not isinstance(text,str) or len(text)>1000 or not (text.strip() or note.get("frame"))):
            raise ValueError("Invalid clip or timestamp")
        t=f"{ms//60000:02}:{ms//1000%60:02}.{ms%1000:03}"
        info=dict(clipIndex=idx,clip=entry["clips"][idx],ms=ms,time=t,comment=text.strip())
        if note.get("frame"):
            frame={"images":[note["frame"]]}
            if not isinstance(note["frame"],str) or len(note["frame"])>2100000:
                raise ValueError("Oversized frame")
            if root is None:
                images(frame)
            else:
                paths,_=attachments(root,frame,f"{mid}-f{i}")
                info["frame"]=paths[0]
        result.append(info)
    return result


def check_feedback(entry, data):
    key = entry["task"]
    text = entry["text"]
    if not isinstance(key, str) or key not in data["items"]:
        raise ValueError("Unknown assignment")
    if entry["result"] not in RESULTS or not isinstance(text, str) or not 0 < len(text.strip()) <= 3000:
        raise ValueError("Invalid feedback")


def feedback(root, data, entry, mid, now, source):
    check_feedback(entry, data)
    key = entry["task"]
    thread = data["threads"].get(key,[])
    if any(m["id"] == mid for m in thread):
        return
    videos = clips(root,entry)
    notes=video_notes(entry,root,mid)
    paths,originals = attachments(root,entry,mid)
    add_photos(data,key,paths,now,"Feedback · "+data["items"][key]["title"],originals)
    data["threads"][key] = thread
    thread.append(dict(id=mid, videoNotes=notes, clips=videos, attachments=paths, originals=originals, author=source, text=entry["text"].strip(),
                       result=entry["result"], updated=now))
    item = data["items"][key]
    item.update(status="review",updated=now)
    data["history"].insert(0,dict(id=key,**item,action="Feedback · "+entry["result"]))


def resolve_id(items, ref, create=False):
    if ref in items:
        return ref
    token=ref.rsplit("#task=",1)[-1].strip()
    try:
        guid=str(uuid.UUID(token))
    except ValueError:
        if create and token and "#task=" not in ref and "://" not in ref:
            return ref
        raise SystemExit("Unknown task reference. Run list to find the correct ID.")
    for key,item in items.items():
        if item["guid"]==guid:
            return key
    raise SystemExit("Unknown GUID in this project. Use a short ID for new tasks.")


def launcher_identity(root, project_id, instance):
    # A copied board can have the same project ID in a different checkout.
    key = json.dumps([os.path.normcase(str(root.resolve())),project_id,instance])
    return hashlib.sha256(key.encode()).hexdigest()


def launcher_records(root, project_id):
    try:
        markers = sorted(root.glob("launcher-*.json"), reverse=True)
    except OSError:
        return
    for marker in markers:
        if not re.fullmatch(r"launcher-[0-9]{19}-[a-f0-9]{32}\.json", marker.name):
            continue
        try:
            if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 512:
                continue
            record = json.loads(marker.read_bytes())
            port = record["port"]
            if type(port) is not int or not 1024 <= port <= 65535:
                continue
            identity = launcher_identity(root, project_id, marker.stem.split("-")[-1])
            if record["identity"] != identity:
                continue
            yield port, identity
        except (OSError, ValueError, KeyError, TypeError):
            continue


def dashboard_url(root, project_id):
    """Use only a verified listener on loopback. Never follow redirects or use a proxy."""
    deadline = time.monotonic() + .75
    checked = {}
    for port, identity in launcher_records(root, project_id):
        if time.monotonic() >= deadline:
            break
        if port not in checked:
            checked[port] = None
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=.2)
            try:
                conn.request("GET", "/launcher-id")
                with conn.getresponse() as response:
                    if response.status == 200:
                        checked[port] = response.read(65)
            except (OSError, ValueError, http.client.HTTPException):
                pass
            finally:
                conn.close()
        if checked[port] == identity.encode():
            return f"http://127.0.0.1:{port}/"
    return (root/"index.html").as_uri()


class DashboardServer(ThreadingHTTPServer):
    # Windows SO_REUSEADDR can allow two listeners on the same port.
    allow_reuse_address = os.name != "nt"
    allow_reuse_port = False


def bind_dashboard(root, project_id, handler, requested):
    """Reserve ports across projects even while their launchers are closed."""
    folder = stack_update.state_folder(root).parent / "dashboard-ports"
    key = launcher_identity(root, project_id, "port")
    with stack_update.exclusive(folder):
        path = folder / "projects.json"
        ports = json.loads(path.read_bytes()) if path.exists() else {}
        if not isinstance(ports, dict) or any(type(p) is not int or not 1024 <= p <= 65535 for p in ports.values()):
            raise SystemExit("Invalid dashboard port settings in " + str(path))
        taken = {port for owner,port in ports.items() if owner != key}
        if requested in taken:
            raise SystemExit("Another dashboard has reserved this port. Choose a different port.")
        preferred = requested or ports.get(key)
        if not preferred:
            # Recover the last beta.6 address when its launcher marker survived shutdown.
            preferred = next((p for p,_ in launcher_records(root,project_id) if p not in taken), None)
        first = int(key[:8],16) % 12000
        candidates = [preferred] if preferred else []
        candidates.extend(18000 + (first + n) % 12000 for n in range(12000))
        for port in candidates:
            if port in taken:
                continue
            try:
                server = DashboardServer(("127.0.0.1",port),handler)
            except OSError as exc:
                if exc.errno not in (errno.EADDRINUSE,errno.EACCES):
                    raise
                if requested:
                    raise SystemExit(f"Port {port} is busy or unavailable. Close its listener and try again.")
                continue
            try:
                if ports.get(key) != (preferred or port):
                    ports[key] = preferred or port
                    save(path, json.dumps(ports,indent=2))
            except BaseException:
                server.server_close()
                raise
            return server, ports[key]
        raise SystemExit("No local dashboard port available.")


def task_url(base,item):
    return base+"#task="+item["guid"]


def ensure_guids(items):
    seen=set()
    for key,item in items.items():
        if "guid" not in item:
            item["guid"]=str(uuid.uuid4())
        try:
            guid=str(uuid.UUID(item["guid"]))
        except (TypeError,ValueError,AttributeError):
            raise SystemExit(f"Malformed GUID on {key}. Check board.json.")
        if guid in seen or (guid in items and guid!=key):
            raise SystemExit(f"Duplicate or ambiguous GUID on {key}. Check board.json.")
        item["guid"]=guid
        seen.add(guid)


def configure_theme(root,data,args):
    current=data.get("theme") or {}
    if args.agent and current and current.get("owner")!="agent":
        raise SystemExit("User theme preserved. Automatic theming is locked.")
    theme={} if args.reset else current.copy()
    if args.style:
        theme["style"]=args.style
    elif args.banner or args.base or args.accent:
        theme.setdefault("style","arcade")
    for key in ("accent","base"):
        value=getattr(args,key)
        if value:
            if not re.fullmatch("#[a-fA-F0-9]{6}",value):
                raise SystemExit("Use a six-digit hex color with #")
            theme[key]=value
    if args.no_banner:
        theme.pop("banner",None)
    if args.banner:
        path=args.banner.resolve(strict=True)
        if path.stat().st_size>20*1024*1024:
            raise SystemExit("Use a banner no larger than 20 MiB")
        from PIL import Image
        with Image.open(path,formats=["PNG","JPEG","WEBP"]) as image:
            if image.width*image.height>36000000 or getattr(image,"n_frames",1)!=1:
                raise SystemExit("Use a still banner up to 36 megapixels")
            image.load()
            ext={"PNG":"png","JPEG":"jpg","WEBP":"webp"}[image.format]
        name="banner-"+uuid.uuid4().hex+"."+ext
        shutil.copyfile(path,root/name)
        theme["banner"]=name
    if args.focus is not None:
        theme["focus"]=args.focus
    theme["owner"]="agent" if args.agent or args.unlock else "user"
    data["theme"]=theme





def board_template():
    assets=Path(__file__).resolve().parents[1]/"assets"
    return ((assets/"board.html").read_text(encoding="utf-8-sig")
            .replace("/*STUDIO_CSS*/",(assets/"studio.css").read_text(encoding="utf-8-sig"))
            .replace("/*STUDIO_JS*/",(assets/"studio.js").read_text(encoding="utf-8-sig")))


def update(root, args, change=None):
    file = root / "board.json"
    data = json.loads(file.read_text(encoding="utf-8-sig")) if file.exists() else dict(
        name=root.parent.name, items={}, shots=[], history=[])
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    items = data["items"]
    fresh = "taskVersions" not in data or "revision" not in data or data.get("themeVersion")!=1 or data.get("t3Version")!=4 or data.get("mediaVersion") != 4 or "projectId" not in data or "threads" not in data
    data["mediaVersion"] = 4
    fresh = fresh or data.get("identityVersion")!=1 or any("guid" not in v for v in items.values())
    data["identityVersion"]=1
    data["themeVersion"]=1
    data["t3Version"]=4
    ensure_guids(items)
    threads = data.setdefault("threads", {})
    data.setdefault("projectId", uuid.uuid4().hex)
    imported = []
    for path in sorted(root.glob("request-*.json"), key=lambda f: f.stat().st_mtime_ns):
        if not re.fullmatch(r"request-[a-f0-9]{32}\.json", path.name) or path.is_symlink():
            continue
        try:
            if path.stat().st_size > MAX_REQUEST:
                raise ValueError("Oversized request")
            entry = json.loads(path.read_text(encoding="utf8"))
            key = "Q-" + path.stem[8:20]
            if isinstance(entry,dict) and entry.get("action") == "feedback":
                if entry.get("projectId") != data["projectId"]:
                    raise ValueError("Wrong project")
                feedback(root,data,entry,path.stem[8:],now,"dashboard")
            elif key not in items:
                item = validate(entry, data["projectId"])
                item["guid"]=str(uuid.UUID(hex=path.stem[8:]))
                item["clips"] = clips(root,entry)
                item["videoNotes"] = video_notes(entry,root,path.stem[8:])
                item["attachments"],item["originals"] = attachments(root,entry,path.stem[8:])
                add_photos(data,key,item["attachments"],now,item["title"],item["originals"])
                item.update(updated=now, status="planned", source="dashboard")
                items[key] = item
                data["history"].insert(0, dict(id=key, **item))
            imported.append(path)
        except (ValueError, OSError, TypeError, KeyError) as error:
            print(f"Skipped {path.name}: {error}", file=sys.stderr)
    ensure_guids(items)
    if getattr(args,"id",None) is not None:
        args.id=resolve_id(items,args.id,args.command=="set")
    if isinstance(getattr(args,"item",None),str) and args.item:
        args.item=resolve_id(items,args.item)
    if args.command in ("list","get"):
        base=dashboard_url(root,data["projectId"])
        links={k:task_url(base,item) for k,item in items.items()}
        if args.command=="get":
            key=args.id
            print(json.dumps(dict(id=key,item=items[key],link=links[key],thread=threads.get(key,[]),
                                  sessions=agents.linked_sessions(root,data["projectId"],items[key]["guid"]),
                                  shots=[shot for shot in data["shots"] if shot.get("id")==key],
                                  history=[e for e in data["history"] if e["id"]==key]),indent=2))
        if args.command!="list" and not imported and not fresh:
            return
    if args.command == "list":
        queue = {k:v for k,v in items.items() if v.get("source")=="dashboard" and v["status"]=="planned"}
        pending = {key:[m for m in messages if m["author"]!="agent" and not m.get("handled")]
                   for key,messages in threads.items()}
        print(json.dumps(dict(dashboard=base,theme=data.get("theme"),attachmentRoot=str(root),feedback={k:v for k,v in pending.items() if v}, inbox=queue,
                              items=items, links=links, threads=threads,studio={k:v for k,v in data.get("studio",{}).items() if k!="assets"},assetCount=len(data.get("studio",{}).get("assets",[])), recent=data["shots"][:3]), indent=2))
        if not imported and not fresh:
            return
    event = None
    try:
        if studio.apply(root,data,args,now,resolve_id,change):
            fresh=True
    except (OSError,ValueError,TypeError,OverflowError,SystemExit) as exc:
        if change is not None:
            raise ValueError(str(exc)) from exc
        raise SystemExit(str(exc)) from exc
    if args.command=="theme":
        configure_theme(root,data,args)
        fresh=True
    if args.command == "init" and args.name:
        data["name"] = args.name
    if args.command == "set":
        key = args.id
        previous = items.get(key, {})
        item = dict(kind="task", status="planned", priority="normal", note="")
        item.update(previous)
        if not previous:
            item["guid"]=str(uuid.uuid4())
        for field in ("title", "kind", "status", "priority", "note"):
            value = getattr(args, field)
            if value is not None:
                item[field] = value
        if not item.get("title", "").strip():
            raise SystemExit("New items need --title")
        thread=None
        auto=args.t3=="auto"
        should_link=not previous or (args.status=="active" and previous.get("status")!="active")
        if args.t3!="none" and (not auto or (should_link and args.session=="auto")):
            thread=t3bridge.project_thread(root.parent,"current" if auto else args.t3)
            if not thread and not auto:
                raise SystemExit("No verified T3 thread in this project. Check t3-current or supply the exact project thread ID.")
            if thread:
                t3bridge.attach_thread(item,thread,now)
        external=None
        if args.session not in ("auto","none"):
            external=agents.standalone(root.parent,args.session)
            if not external or (args.session=="current" and t3bridge.project_thread(root.parent)):
                raise SystemExit("No verified standalone session for this project. Check session-current or use provider:ID.")
        elif args.session=="auto" and auto and should_link and not thread:
            external=agents.standalone(root.parent)
        linked=external and agents.link_session(root,data["projectId"],item["guid"],*external)
        if linked or previous != item:
            item["updated"] = now
            items[key] = item
            event = dict(id=key, **item)
            if linked:
                event["action"]="Linked "+agents.NAMES[external[0]]
    if args.command in ("relate","unrelate"):
        left=args.id
        right=resolve_id(items,args.other)
        if left==right:
            raise SystemExit("Choose two different tasks")
        for key,other in ((left,right),(right,left)):
            item=items[key]
            related=item.setdefault("related",[])
            guid=items[other]["guid"]
            if (guid in related)==(args.command=="relate"):
                continue
            if args.command=="relate":
                related.append(guid)
            else:
                related.remove(guid)
            item["updated"]=now
            data["history"].insert(0,dict(id=key,**item,action=args.command+" "+other))
            fresh=True
    if args.command in ("ask","reply","feedback"):
        key = args.id
        if key not in items or not args.text.strip() or len(args.text)>3000:
            raise SystemExit("Use an existing work ID and 1â€“3000 characters")
        if args.command == "feedback":
            uploads = []
            for path in args.image:
                if len(uploads)>=4 or path.stat().st_size>MAX_BYTES:
                    raise SystemExit("Up to four screenshots of 8 MiB each")
                uploads.append("data:image/auto;base64,"+base64.b64encode(path.read_bytes()).decode())
            videos=[]
            if len(args.clip)>2:
                raise SystemExit("Up to two clips per message")
            for path in args.clip:
                with path.open("rb") as f:
                    videos.append(save_clip(root,f,path.stat().st_size,path.suffix.lower()))
            feedback(root,data,dict(task=key,text=args.text,result=args.result,images=uploads,clips=videos),
                     uuid.uuid4().hex,now,"chat")
        else:
            thread = threads.setdefault(key,[])
            unread = [m for m in thread if m["author"]!="agent" and not m.get("handled")]
            if args.command == "reply":
                if not thread or (unread and args.through != unread[-1]["id"]) or (not unread and args.through):
                    raise SystemExit("Run list and review the latest feedback before replying")
                for message in unread:
                    message["handled"] = now
                state = args.next
            else:
                if unread:
                    raise SystemExit("Unanswered feedback. Use reply --next retest")
                state = "test"
            thread.append(dict(id=uuid.uuid4().hex,author="agent",text=args.text.strip(),updated=now,state=state))
            item = items[key]
            item.update(updated=now,status={"test":"review","retest":"review","working":"active","done":"done"}[state])
            event = dict(id=key,**item,action="Agent · "+state)
    if args.command=="clip":
        if args.item not in items or not args.caption.strip():
            raise SystemExit("Choose an existing task and a nonempty caption")
        try:
            with args.path.open("rb") as stream:
                src=save_clip(root,stream,args.path.stat().st_size,args.path.suffix.lower())
        except (OSError,ValueError) as exc:
            raise SystemExit(str(exc)) from exc
        item=items[args.item]
        # Existing timeline notes refer to stable, zero-based clip indices.
        item.setdefault("clips",[]).append(src)
        item.setdefault("clipDetails",{})[src]=dict(caption=args.caption.strip(),updated=now,
                                                    poster=clip_poster(root,src))
        item["updated"]=now
        event=dict(id=args.item,title=item["title"],status=item["status"],action="Video clip",
                   note=args.caption.strip(),updated=now)
    if args.command == "shot":
        if args.item and args.item not in items:
            raise SystemExit("Unknown item")
        with args.path.open("rb") as src:
            header = src.read(12)
        if header.startswith(b"\x89PNG\r\n\x1a\n"):
            ext = ".png"
        elif header.startswith(b"\xff\xd8\xff"):
            ext = ".jpg"
        elif header.startswith(b"RIFF") and header[8:] == b"WEBP":
            ext = ".webp"
        else:
            raise SystemExit("Expected a PNG, JPEG or WebP capture")
        folder = root / "screenshots"
        if folder.is_symlink() or folder.resolve().parent != root.resolve():
            raise SystemExit("Use a local screenshots directory")
        folder.mkdir(exist_ok=True)
        dest = folder / (time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:12] + ext)
        shutil.copyfile(args.path, dest)
        data["shots"].insert(0, dict(src="screenshots/"+dest.name, caption=args.caption,
                                     id=args.item, updated=now))
    if event:
        data["history"].insert(0, event)
    if imported or fresh or event or args.command in ("shot", "init","feedback","render","serve") or not file.exists():
        for record in data["history"]+data["shots"]:
            if record.get("id") in items:
                record["guid"]=items[record["id"]]["guid"]
        for key,messages in threads.items():
            if key in items:
                for m in messages:
                    m["taskGuid"]=items[key]["guid"]
        if imported or fresh or event or args.command in ("shot","init","feedback"):
            data["updated"] = now
        data["revision"]=data.get("revision",0)+1
        # A render, launcher restart or unrelated board edit must not flag every task.
        versions=data.setdefault("taskVersions",{})
        captures={}
        for shot in data["shots"]:
            src=shot.get("src")
            captures.setdefault(shot.get("id"),[]).append([src,shot["before"]] if shot.get("before") else src)
        for key,item in items.items():
            content=[item,threads.get(key,[]),captures.get(key,[])]
            digest=hashlib.sha256(json.dumps(content,sort_keys=True).encode()).hexdigest()
            if versions.get(item["guid"],{}).get("digest")!=digest:
                versions[item["guid"]]={"revision":data["revision"],"digest":digest}
        save(file, json.dumps(data, indent=2))
    template = board_template()
    page = root / "index.html"
    save(root/"board-live.js","window.receiveGameBoard?.(JSON.parse("+json.dumps(json.dumps(data))+"));")
    save(page, template.replace("__BOARD__", json.dumps(data).replace("<", r"\u003c")))
    for path in imported:
        path.unlink(missing_ok=True)
    if os.name == "nt":
        script = str(Path(__file__).resolve()).replace("%", "%%")
        save(root / "Open dashboard.cmd", f'@echo off\npython "{script}" --project "%~dp0.." serve\nif errorlevel 1 pause\n')
    if args.command not in ("list","get","serve"):
        target=getattr(args,"id",None) or getattr(args,"item",None)
        base=dashboard_url(root,data["projectId"])
        print(task_url(base,items[target]) if isinstance(target,str) and target else base)
    return data


def validate(entry, project_id):
    if not isinstance(entry, dict) or entry.get("projectId") != project_id:
        raise ValueError("Wrong project")
    if entry["kind"] not in ("task","feature","bug","issue") or entry["priority"] not in ("low","normal","high","critical"):
        raise ValueError("Invalid type or priority")
    for field,limit in (("title",160),("note",12000)):
        if not isinstance(entry[field],str) or len(entry[field]) > limit:
            raise ValueError("Invalid text")
    if not entry["title"].strip():
        raise ValueError("Missing title")
    return {k:entry[k] for k in ("kind","priority","title","note")}


def read_marks(root,board,changes=None):
    # Call under the project lock for writes.
    path=root/"seen.json"
    if path.is_symlink():
        raise ValueError("Invalid seen file")
    state=json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}
    versions=board["taskVersions"]
    dirty=state.get("projectId")!=board["projectId"]
    if dirty:
        state=dict(projectId=board["projectId"],serial=0,
                   seen={guid:v["revision"] for guid,v in versions.items()})
    for guid,revision in (changes or {}).items():
        if guid in versions and type(revision) is int and state["seen"].get(guid,0)<revision<=versions[guid]["revision"]:
            state["seen"][guid]=revision
            dirty=True
    if dirty:
        state["serial"]+=1
        save(path,json.dumps(state))
    return state


def detected_agents(root):
    """Only expose provider names in the live page. Never run a CLI to detect it."""
    found=[]
    for key in agents.TOOLS:
        try:
            if agents.locate(root,key):
                found.append(key)
        except (OSError,RuntimeError):
            continue
    try:
        if t3bridge.find_cli(root.parent) or t3bridge.desktop_found():
            found.append("t3")
    except (OSError,RuntimeError):
        pass
    return ",".join(found)


def serve(root,args,data):
    token = secrets.token_urlsafe()
    launch_lock = threading.Lock()
    answer_lock = threading.Lock()
    receipts = {}
    def reply_to_agent(entry):
        with answer_lock:
            current=json.loads((root/"board.json").read_text(encoding="utf8"))
            if current.get("demo") or current["projectId"]!=entry.get("projectId"):
                raise ValueError("Wrong project")
            key=(entry.get("guid"),entry.get("thread"),entry.get("requestId"))
            if key in receipts:
                return receipts[key]
            response=t3bridge.answer(root.parent,current["items"],entry)
            if response["state"] in ("answered","uncertain"):
                receipts[key]=response
            return response
    def launch(entry):
        if not launch_lock.acquire(blocking=False):
            return t3bridge.result("busy","A thread is already starting. Check T3 Code before retrying.")
        try:
            with locked(root):
                current=json.loads((root/"board.json").read_text(encoding="utf8"))
                if current.get("demo") or current.get("projectId")!=entry.get("projectId"):
                    raise ValueError("Wrong project")
                key=next((k for k,v in current["items"].items() if v["guid"]==entry.get("guid")),None)
                if key is None:
                    raise ValueError("Unknown task")
                item=current["items"][key]
                if entry.get("previous")!=len(item.get("t3Threads",[])):
                    return t3bridge.result("stale","A thread was already started. Reload this board before starting another.")
            result=t3bridge.start(root.parent,key,item,task_url(origin+"/",item))
            if result["state"]=="started":
                try:
                    with locked(root):
                        current=json.loads((root/"board.json").read_text(encoding="utf8"))
                        item=current["items"][key]
                        if item["guid"]!=entry["guid"]:
                            raise ValueError("Task changed")
                        now=datetime.datetime.now().astimezone().isoformat(timespec="seconds")
                        t3bridge.attach_thread(item,result["threadId"],now)
                        current["updated"]=now
                        save(root/"board.json",json.dumps(current,indent=2))
                        update(root,args)
                except (ValueError,KeyError,OSError,RuntimeError):
                    result["message"]="Thread started. Could not update its dashboard record. Keep the ID below."
            return result
        finally:
            launch_lock.release()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, content, mime):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Length",str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.headers.get("Host") != host:
                return self.send_error(403)
            if self.path == "/launcher-id":
                return self.reply(identity.encode(),"text/plain")
            if self.path == "/":
                with locked(root):
                    template=board_template()
                    page=template.replace("__BOARD__",(root/"board.json").read_text(encoding="utf8").replace("<",r"\u003c"))
                    marks=read_marks(root,json.loads((root/"board.json").read_bytes()))
                page=page.replace('id="readState"></script>', 'id="readState">'+json.dumps(marks).replace("<",r"\u003c")+'</script>',1)
                attrs=f'data-token="{token}" data-installed="{detected_agents(root)}"'
                self.reply(page.replace('data-token=""',attrs,1).encode(),"text/html; charset=utf-8")
            elif re.fullmatch(r"/banner-[a-f0-9]{32}\.(png|jpg|webp)",self.path):
                path=root/self.path[1:]
                if path.resolve().parent!=root or path.is_symlink() or not path.is_file():
                    return self.send_error(404)
                self.reply(path.read_bytes(),"image/"+path.suffix[1:].replace("jpg","jpeg"))
            elif re.fullmatch("/"+CLIP_PATH,self.path) or self.path.startswith("/asset/"):
                try:
                    if self.path.startswith("/asset/"):
                        match=re.fullmatch("/asset/([a-f0-9]{32})",self.path)
                        if not match or self.headers.get("Sec-Fetch-Site") not in ("same-origin","none"):
                            return self.send_error(403)
                        library=json.loads((root/"board.json").read_bytes()).get("studio",{}).get("assets",[])
                        asset=next((v for v in library if v["id"]==match[1]),None)
                        if not asset:
                            return self.send_error(404)
                        path=studio.media_path(root,asset)
                    else:
                        path=clip_path(root,self.path[1:])
                    total=path.stat().st_size
                except (ValueError,OSError):
                    return self.send_error(404)
                start,end=0,total-1
                requested=self.headers.get("Range")
                if requested:
                    match=re.fullmatch(r"bytes=(\d*)-(\d*)",requested)
                    if not match or not any(match.groups()):
                        return self.send_error(416)
                    a,b=match.groups()
                    if a:
                        start=int(a)
                        if b:
                            end=min(end,int(b))
                    else:
                        start=max(0,total-int(b))
                    if start>end:
                        return self.send_error(416)
                self.send_response(206 if requested else 200)
                self.send_header("Content-Type",mimetypes.guess_type(path.name)[0] or "application/octet-stream")
                self.send_header("Accept-Ranges","bytes")
                self.send_header("Content-Length",str(end-start+1))
                self.send_header("X-Content-Type-Options","nosniff")
                if requested:
                    self.send_header("Content-Range",f"bytes {start}-{end}/{total}")
                self.end_headers()
                with path.open("rb") as f:
                    f.seek(start)
                    while start<=end:
                        buf=f.read(min(262144,end-start+1))
                        if not buf:
                            break
                        try:
                            self.wfile.write(buf)
                        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
                            break
                        start+=len(buf)
            elif re.fullmatch(r"/screenshots/[a-f0-9-]+\.(png|jpg|webp)",self.path):
                path = root/self.path[1:]
                if path.resolve().parent != root/"screenshots" or not path.is_file():
                    return self.send_error(404)
                self.reply(path.read_bytes(),"image/"+path.suffix[1:].replace("jpg","jpeg"))
            else:
                self.send_error(404)

        def do_POST(self):
            if (self.path not in ("/updates","/studio","/play","/mode","/seen","/board","/agents","/add","/upload.mp4","/upload.webm","/t3/status","/t3/start","/t3/threads","/t3/answer") or self.headers.get("Host") != host or
                self.headers.get("Origin") != origin or self.headers.get("X-Board") != token):
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length","0"))
                if self.path=="/updates":
                    if not 0<size<=256:
                        return self.send_error(400)
                    try:
                        query=json.loads(self.rfile.read(size))
                        result=stack_update.run(query["action"],query.get("mode"))
                    except Exception as exc:
                        result={"error":True,"message":str(exc)}
                    return self.reply(json.dumps(result).encode(),"application/json")
                if self.path in ("/studio","/play"):
                    if not 0<size<=512*1024:
                        return self.send_error(400)
                    try:
                        change=json.loads(self.rfile.read(size))
                        if not isinstance(change,dict):
                            raise ValueError("Invalid request")
                        with locked(root):
                            current=json.loads((root/"board.json").read_bytes())
                            if current.get("demo") or change.get("projectId")!=current["projectId"]:
                                raise ValueError("Wrong project")
                            if self.path=="/play":
                                result=studio.launch(root,change,current.get("studio",{}))
                            else:
                                result=update(root,args,change)
                        return self.reply(json.dumps(result).encode(),"application/json")
                    except (OSError,KeyError,ValueError,TypeError) as exc:
                        return self.reply(json.dumps({"error":str(exc)}).encode(),"application/json")
                if self.path=="/mode":
                    if not 0<size<=128:
                        return self.send_error(400)
                    query=json.loads(self.rfile.read(size))
                    if not isinstance(query,dict) or set(query)-{"mode"}:
                        return self.send_error(400)
                    with locked(root):
                        result=project_mode(root.parent,query.get("mode"))
                    return self.reply(json.dumps(result).encode(),"application/json")
                if self.path=="/seen":
                    if not 0<size<=1048576:
                        return self.send_error(400)
                    changes=json.loads(self.rfile.read(size))
                    if not isinstance(changes,dict):
                        return self.send_error(400)
                    with locked(root):
                        marks=read_marks(root,json.loads((root/"board.json").read_bytes()),changes)
                    return self.reply(json.dumps(marks).encode(),"application/json")
                if self.path=="/board":
                    if not 0<size<=128:
                        return self.send_error(400)
                    query=json.loads(self.rfile.read(size))
                    current=(root/"board.json").read_bytes()
                    board=json.loads(current)
                    with locked(root):
                        marks=read_marks(root,board)
                    if isinstance(query,dict) and query.get("revision")==board["revision"]:
                        if query.get("seen")!=marks["serial"]:
                            return self.reply(json.dumps({"marks":marks}).encode(),"application/json")
                        self.send_response(204)
                        self.send_header("Cache-Control","no-store")
                        self.end_headers()
                        return
                    return self.reply(json.dumps(dict(board,marks=marks)).encode(),"application/json")
                if self.path=="/agents":
                    if not 0<size<=65536:
                        return self.send_error(400)
                    entry=json.loads(self.rfile.read(size))
                    if not isinstance(entry,dict):
                        return self.send_error(400)
                    try:
                        result=agents.request(root,entry,origin+"/")
                    except ValueError as exc:
                        result={"error":str(exc)}
                    except (OSError,agents.sqlite3.Error):
                        result={"error":"Could not access the local session or CLI. Check the dashboard and project folder."}
                    return self.reply(json.dumps(result).encode(),"application/json")
                if self.path.startswith("/t3/"):
                    if not 0<size<=(131072 if self.path=="/t3/answer" else 1024):
                        return self.send_error(400)
                    entry=json.loads(self.rfile.read(size))
                    if not isinstance(entry,dict):
                        return self.send_error(400)
                    if self.path=="/t3/answer":
                        result=reply_to_agent(entry)
                    elif self.path=="/t3/threads":
                        current=json.loads((root/"board.json").read_text(encoding="utf8"))
                        result=t3bridge.thread_states(root.parent,current["items"])
                    else:
                        result=t3bridge.probe(root.parent) if self.path=="/t3/status" else launch(entry)
                    return self.reply(json.dumps(result).encode(),"application/json")
                if self.path.startswith("/upload."):
                    src=save_clip(root,self.rfile,size,Path(self.path).suffix)
                    return self.reply(src.encode(),"text/plain")
                if not 0 < size <= MAX_REQUEST:
                    raise ValueError()
                entry = json.loads(self.rfile.read(size))
                with locked(root):
                    if isinstance(entry,dict) and entry.get("action")=="feedback":
                        latest=json.loads((root/"board.json").read_text(encoding="utf-8-sig"))
                        if entry.get("projectId")!=latest["projectId"]:
                            raise ValueError("Wrong project")
                        check_feedback(entry,latest)
                    else:
                        validate(entry,data["projectId"])
                    clips(root,entry)
                    video_notes(entry)
                    images(entry)
                    request = root/("request-"+uuid.uuid4().hex+".json")
                    save(request,json.dumps(entry,ensure_ascii=False))
                    snapshot=update(root,args)
                    if request.exists():
                        return self.send_error(500)
            except (KeyError,ValueError,TypeError):
                return self.send_error(400)
            self.reply(json.dumps(snapshot).encode(),"application/json")

    # Serialize discovery and registration so a double-click can't start two servers.
    with locked(root):
        live=dashboard_url(root,data["projectId"])
        if not live.startswith("http://"):
            server,preferred=bind_dashboard(root,data["projectId"],Handler,args.port)
            host = "127.0.0.1:" + str(server.server_port)
            origin = "http://" + host
            instance=uuid.uuid4().hex
            identity=launcher_identity(root,data["projectId"],instance)
            marker=root/f"launcher-{time.time_ns()}-{instance}.json"
            try:
                save(marker,json.dumps(dict(port=server.server_port,identity=identity)))
            except BaseException:
                server.server_close()
                raise
    if live.startswith("http://"):
        if args.port and live != f"http://127.0.0.1:{args.port}/":
            raise SystemExit("Close the running dashboard before changing its port.")
        print(live.rstrip("/"), " Dashboard already running.",flush=True)
        if not args.no_browser:
            webbrowser.open(live)
        return
    with server:
        try:
            if server.server_port != preferred:
                print(f"Port {preferred} is unavailable. Using a temporary address. Restart when port {preferred} is free to restore saved links.",file=sys.stderr)
            print(origin, " Close this window to stop the dashboard.",flush=True)
            if not args.no_browser:
                webbrowser.open(origin)
            server.serve_forever()
        finally:
            marker.unlink(missing_ok=True)


MODES = ("auto","on","off")


def game_marker(project):
    """Inspect only local project markers and bounded entry points. Never run project code."""
    def local(path):
        try:
            path.resolve().relative_to(project)
            return path.is_file()
        except (OSError,ValueError,RuntimeError):
            return False

    def sample(path):
        if local(path):
            with path.open("rb") as stream:
                return stream.read(131072).decode("utf-8-sig","ignore")
        return ""

    for marker,engine in (("project.godot","Godot"),("game.project","Defold"),
                          ("ProjectSettings/ProjectVersion.txt","Unity")):
        if local(project/marker):
            return engine
    for pattern,engine in (("*.uproject","Unreal"),("*.yyp","GameMaker"),("*.rmmzproject","RPG Maker"),
                           ("*.rpgproject","RPG Maker"),("*.c3p","Construct"),("game/*.rpy","Ren'Py")):
        if any(local(p) for p in project.glob(pattern)):
            return engine
    try:
        manifest=json.loads(sample(project/"package.json") or "{}")
    except ValueError:
        manifest={}
    if isinstance(manifest,dict):
        for field in ("dependencies","devDependencies"):
            deps=manifest.get(field)
            if isinstance(deps,dict):
                for engine in ("phaser","kaboom","kaplay","excalibur","melonjs","@playcanvas/engine","playcanvas"):
                    if engine in deps:
                        return engine
    for name,pattern,engine in (
        ("Cargo.toml",r"(?m)^\s*bevy\s*=","Bevy"),
        ("main.lua",r"function\s+love\.(?:load|draw|update)\s*\(","LÖVE"),
        ("main.py",r"(?m)^(?:from|import)\s+(?:pygame|arcade|panda3d|ursina)\b","Python game library"),
        ("game.py",r"(?m)^(?:from|import)\s+(?:pygame|arcade|panda3d|ursina)\b","Python game library"),
        ("main.cpp",r'#include\s*[<"]raylib\.h[>"]',"raylib")):
        if re.search(pattern,sample(project/name)):
            return engine
    web="\n".join(sample(project/folder/name) for folder in ("","src")
                  for name in ("index.html","main.js","main.ts","game.js","game.ts","index.ts","index.js"))
    if re.search(r"\bnew\s+(?:Phaser|Excalibur)\.Game\s*\(",web):
        return "Web game engine"
    if (re.search(r"\brequestAnimationFrame\s*\(",web)
        and re.search(r"(?i)\b(?:canvas|getContext|webgl)\b",web)
        and re.search(r"(?i)\b(?:gameOver|gameLoop|playerScore|respawn|enemies)\b",web)):
        return "Browser game loop"
    return None


def project_mode(project,change=None,game=False):
    path=project/".game-dashboard.json"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Expected a local .game-dashboard.json file")
    config=json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    if not isinstance(config,dict):
        raise ValueError("Expected an object in .game-dashboard.json")
    if change is not None:
        if change not in MODES:
            raise ValueError("Choose auto, on or off")
        config["mode"]=change
        save(path,json.dumps(config,indent=2)+"\n")
    mode=config.get("mode","auto")
    if mode not in MODES:
        raise ValueError("Invalid .game-dashboard.json mode. Choose auto, on or off.")
    if mode!="auto":
        return dict(mode=mode,enabled=mode=="on",reason="Project override")
    marker=game_marker(project)
    if not marker and game:
        marker="Game confirmed for this command"
    return dict(mode=mode,enabled=bool(marker),reason=marker or "No game markers detected")



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--game",action="store_true",help="Confirm a game for this invocation in auto mode")
    commands = parser.add_subparsers(dest="command", required=True)
    studio.commands(commands)
    commands.add_parser("init").add_argument("--name")
    commands.add_parser("mode").add_argument("value",nargs="?",choices=MODES)
    commands.add_parser("session-current",help="Check standalone session identity without writing")
    commands.add_parser("t3-current",help="Check the current project thread without writing")
    commands.add_parser("list")
    for op in ("link","get","relate","unrelate"):
        sub=commands.add_parser(op)
        if op=="link":
            sub.add_argument("id",nargs="?",help="Task ID or GUID. Omit for the dashboard URL.")
        else:
            sub.add_argument("id")
        if op in ("relate","unrelate"):
            sub.add_argument("other")
    commands.add_parser("render")
    theme=commands.add_parser("theme")
    theme.add_argument("--style",type=str.lower,choices=["arcade","fantasy","scifi","cozy","summit1g","xqc"])
    theme.add_argument("--accent")
    theme.add_argument("--base")
    theme.add_argument("--focus",type=int,choices=range(101),metavar="0..100")
    banner=theme.add_mutually_exclusive_group()
    banner.add_argument("--banner",type=Path)
    banner.add_argument("--no-banner",action="store_true")
    owner=theme.add_mutually_exclusive_group()
    owner.add_argument("--agent",action="store_true")
    owner.add_argument("--unlock",action="store_true")
    theme.add_argument("--reset",action="store_true")
    launch=commands.add_parser("serve")
    launch.add_argument("--no-browser",action="store_true")
    launch.add_argument("--port",type=int,help="Remember a specific local port for this project")
    edit = commands.add_parser("set")
    edit.add_argument("id")
    edit.add_argument("--title")
    edit.add_argument("--session",default="auto",metavar="auto|current|none|provider:ID",
                      help="Link a verified standalone session on creation or activation, require a match, skip or specify a provider session")
    edit.add_argument("--t3",default="auto",metavar="auto|current|none|ID|URL",
                      help="Link current T3 thread on creation or activation, require a match, skip, or specify a project thread")
    edit.add_argument("--kind", choices="task feature bug issue".split())
    edit.add_argument("--priority", choices="low normal high critical".split())
    edit.add_argument("--status", choices="planned active blocked review done".split())
    notes=edit.add_mutually_exclusive_group()
    notes.add_argument("--note",help="Plain text or Markdown description")
    notes.add_argument("--note-file",type=Path,help="Load a UTF-8 Markdown description from a file")
    for action in ("ask","reply","feedback"):
        sub = commands.add_parser(action)
        sub.add_argument("id")
        sub.add_argument("text")
        if action=="reply":
            sub.add_argument("--through")
            sub.add_argument("--next",choices=("retest","working","done"),required=True)
        if action=="feedback":
            sub.add_argument("--clip",action="append",default=[],type=Path)
            sub.add_argument("--image",action="append",default=[],type=Path)
            sub.add_argument("--result",choices=RESULTS,default="Comment")
    clip=commands.add_parser("clip",help="Attach a local MP4 or WebM to a task")
    clip.add_argument("path",type=Path)
    clip.add_argument("--item",required=True,help="Task ID or GUID")
    clip.add_argument("--caption",required=True)
    shot = commands.add_parser("shot")
    shot.add_argument("path", type=Path)
    shot.add_argument("--caption", required=True)
    shot.add_argument("--item")
    args = parser.parse_args()
    if args.command=="serve" and args.port is not None and not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535.")
    if args.command=="set" and args.note_file is not None:
        try:
            args.note=args.note_file.read_text(encoding="utf-8-sig").rstrip("\r\n")
        except (OSError,UnicodeError) as error:
            parser.error(str(error))
    project = args.project.resolve(strict=True)
    if not project.is_dir():
        parser.error("Choose a project folder")
    try:
        state=project_mode(project,getattr(args,"value",None),args.game)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    if args.command=="mode":
        print(json.dumps(state))
        return
    if args.command=="session-current":
        current=None if t3bridge.project_thread(project) else agents.standalone(project)
        print(json.dumps(dict(provider=current[0],session=current[1]) if current else None))
        return
    if args.command=="t3-current":
        thread=t3bridge.project_thread(project)
        print(json.dumps(dict(threadId=thread,url=t3bridge.thread_url(thread,t3bridge.environment_id()))))
        return
    root = project / ".game-dashboard"
    if root.is_symlink() or root.resolve().parent != project:
        parser.error("Use a local dashboard directory")
    if args.command=="link":
        # Resolving a handoff link must not import pending feedback or rewrite the board.
        if not (root/"board.json").is_file():
            parser.error("No dashboard here. Check the project folder.")
        board=json.loads((root/"board.json").read_bytes())
        if not board.get("projectId") or any(not item.get("guid") for item in board["items"].values()):
            parser.error("Run render to upgrade this dashboard before linking.")
        base=dashboard_url(root,board["projectId"])
        if args.id is not None:
            base=task_url(base,board["items"][resolve_id(board["items"],args.id)])
        print(base)
        return
    if not state["enabled"]:
        # A deliberate launcher open remains available to change preferences.
        if args.command=="serve" and (root/"board.json").is_file() and (root/"index.html").is_file():
            data=json.loads((root/"board.json").read_bytes())
            if "taskVersions" in data:
                protect_local_data(root)
                return serve(root,args,data)
        parser.error(state["reason"]+". Dashboard tracking is inactive. Use mode on to enable it or mode auto for detection.")
    root.mkdir(exist_ok=True)
    protect_local_data(root)
    with locked(root):
        data = update(root,args)
    if args.command=="list":
        try:
            status=stack_update.run()
            if status["notify"] or status["message"] and not status["error"]:
                print("Game Dashboard:",status["message"] or "Update available "+status["latest"],file=sys.stderr)
        except Exception:
            pass  # Update checks must never break board commands.
    if args.command == "serve":
        serve(root,args,data)


from contextlib import contextmanager


@contextmanager
def locked(root):
    lock = root / ".writing"
    for _ in range(100):
        try:
            lock.mkdir()
            break
        except FileExistsError:
            time.sleep(.05)
    else:
        raise RuntimeError("Dashboard busy. Check for a stale .writing directory before retrying.")
    try:
        yield
    finally:
        lock.rmdir()


if __name__ == "__main__":
    main()
