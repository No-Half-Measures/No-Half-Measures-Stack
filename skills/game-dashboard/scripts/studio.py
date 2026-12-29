"""Project-local build registry, design notes, testing evidence and asset catalog."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid
import webbrowser

KINDS = {
    "Image": "png jpg jpeg webp gif avif bmp",
    "Sound": "wav ogg mp3 m4a flac",
    "Video": "mp4 webm",
    "Model": "glb gltf obj fbx blend dae usdz stl",
    "Animation": "anim animation controller bvh aseprite",
    "Texture": "tga dds hdr exr ktx2 psd",
    "Material": "mat shader shadergraph material",
    "Scene": "unity tscn scn prefab umap",
    "Font": "ttf otf woff woff2",
}
EXT = {"."+ext:kind for kind,exts in KINDS.items() for ext in exts.split()}
PLAYABLE = {".exe",".html",".htm",".x86_64"}
EXCLUDE = {"node_modules","library","obj","temp","logs","intermediate","saved","__pycache__","target","venv","deriveddatacache"}
FORM_KINDS = ("wiki","milestone","health","replay","compare")


def commands(sub):
    build=sub.add_parser("build",help="Register a playable project file without running it")
    build.add_argument("path")
    build.add_argument("--name",required=True)
    build.add_argument("--notes",default="")
    build.add_argument("--item",action="append",default=[])
    build.add_argument("--size-mb",type=float)
    assets=sub.add_parser("assets",help="Index supported local assets in a project folder")
    assets.add_argument("path",nargs="?",default=".")
    asset=sub.add_parser("asset",help="Register one asset with an optional image or video preview")
    asset.add_argument("path")
    asset.add_argument("--preview")
    for kind in FORM_KINDS:
        parser=sub.add_parser(kind)
        if kind=="compare":
            parser.add_argument("before",help="Existing screenshot src from get or list")
            parser.add_argument("after",help="Matching screenshot src after the change")
            parser.add_argument("--remove",action="store_true",help="Unlink without deleting either capture")
        elif kind in ("milestone","wiki"):
            parser.add_argument("name")
            parser.add_argument("--text",required=kind=="wiki",default="")
            if kind=="milestone":
                parser.add_argument("--item",action="append",default=[])
        else:
            parser.add_argument("--build",default="")
            if kind=="replay":
                parser.add_argument("--item",required=True)
                parser.add_argument("--steps",required=True)
                parser.add_argument("--logs",default="")
                parser.add_argument("--clip",help="Path of an existing clip on this task")
            else:
                parser.add_argument("--scenario",default="Gameplay")
                for field in ("fps","memory","errors","size"):
                    parser.add_argument("--"+field,type=float)


def local(project,value,folder=False):
    if not isinstance(value,str) or not value or "\x00" in value:
        raise ValueError("Expected a project path")
    path=Path(value)
    if path.is_absolute() or path.drive or path.root or ":" in value or ".." in path.parts:
        raise ValueError("Choose a relative path within this project")
    if any(part.startswith(".") for part in path.parts):
        raise ValueError("Hidden folders are excluded")
    target=project/path
    if target.resolve()!=target or (not target.is_dir() if folder else not target.is_file()):
        raise ValueError("Missing file or non-local path. Check the registered path.")
    return target


def digest(file):
    h=hashlib.sha256()
    with file.open("rb") as stream:
        for buf in iter(lambda:stream.read(1024*1024),b""):
            h.update(buf)
    return h.hexdigest()


def launch(root,entry,record):
    # Paths and arguments are never accepted from the browser.
    build=next((b for b in record.get("builds",[]) if b["id"]==entry.get("id")),None)
    if not build or entry.get("digest")!=build["digest"]:
        raise ValueError("Refresh and select the build again.")
    path=local(root.parent,build["path"])
    ext=path.suffix.lower()
    if ext not in PLAYABLE or digest(path)!=build["digest"]:
        raise ValueError("This build has changed. Register the new version before playing.")
    if ext in (".html",".htm"):
        if not webbrowser.open(path.as_uri(),new=2):
            raise ValueError("Could not open the default browser.")
    elif (os.name=="nt" and ext==".exe") or (sys.platform.startswith("linux") and ext==".x86_64"):
        subprocess.Popen([str(path)],cwd=path.parent,close_fds=True)
    else:
        raise ValueError("This build targets a different platform.")
    return {"opened":True}


def media_path(root,asset):
    path=local(root.parent,asset.get("preview") or asset["path"])
    if EXT.get(path.suffix.lower()) not in ("Image","Sound","Video"):
        raise ValueError("No browser preview")
    return path


def catalog(project,studio,args):
    previous={a["path"]:a for a in studio.get("assets",[])}
    def add(path,preview=None):
        rel=path.relative_to(project).as_posix()
        kind=EXT.get(path.suffix.lower())
        if not kind:
            raise ValueError("Unsupported asset type")
        row=dict(path=rel,kind=kind,size=path.stat().st_size,
                 id=previous.get(rel,{}).get("id") or uuid.uuid4().hex)
        preview=preview or previous.get(rel,{}).get("preview")
        if preview:
            row["preview"]=preview
        return row
    if args.command=="asset":
        preview=None
        if args.preview:
            src=local(project,args.preview)
            if EXT.get(src.suffix.lower()) not in ("Image","Video"):
                raise ValueError("Use an image or video as the preview")
            preview=src.relative_to(project).as_posix()
        row=add(local(project,args.path),preview)
        previous[row["path"]]=row
        result=previous
    else:
        folder=local(project,args.path,True)
        result={key:v for key,v in previous.items() if folder not in (project/key).parents}
        for base,dirs,files in os.walk(folder):
            dirs[:]=[name for name in dirs if not name.startswith(".") and name.lower() not in EXCLUDE
                     and (Path(base)/name).resolve()==Path(base)/name]
            for name in files:
                path=Path(base)/name
                if name.startswith(".") or path.suffix.lower() not in EXT or path.resolve()!=path or not path.is_file():
                    continue
                if len(result)>=10000:
                    raise ValueError("Catalog limit is 10,000 assets. Index a smaller folder.")
                row=add(path)
                result[row["path"]]=row
    studio["assets"]=sorted(result.values(),key=lambda v:v["path"].lower())


def number(value,key):
    if value is None or value=="":
        return None
    val=float(value)
    if not math.isfinite(val) or val<0 or val>1e12 or (key=="errors" and not val.is_integer()):
        raise ValueError("Enter valid positive measurements or zero")
    return val


def edit(data,kind,entry,now,resolve):
    studio=data.setdefault("studio",{})
    items=data["items"]
    def text(key,limit=160,required=False):
        value=entry.get(key) or ""
        if not isinstance(value,str) or len(value)>limit or (required and not value.strip()):
            raise ValueError("Check "+key)
        return value.strip()
    if kind=="compare":
        shots={s["src"]:s for s in data["shots"]}
        before=shots.get(text("before",required=True))
        after=shots.get(text("after",required=True))
        if not before or not after or before is after or before.get("id")!=after.get("id"):
            raise ValueError("Choose two different screenshots from the same task or two project screenshots.")
        if entry.get("remove") is True:
            if after.get("before")!=before["src"]:
                raise ValueError("This pair no longer exists.")
            del after["before"]
        else:
            if after.get("before") or before.get("before")==after["src"]:
                raise ValueError("This after shot or the reverse pair is already linked. Unlink it first.")
            after["before"]=before["src"]
    elif kind in ("wiki","milestone"):
        name=text("name",required=True)
        group=studio.setdefault(kind,[])
        record=next((v for v in group if v["name"].casefold()==name.casefold()),None)
        if record is None:
            record={}
            group.insert(0,record)
        record.update(name=name,text=text("text",32000,kind=="wiki"),updated=now)
        if kind=="milestone":
            ids=entry.get("item",[])
            if not isinstance(ids,list):
                raise ValueError("Choose tasks")
            record["items"]=list(dict.fromkeys(resolve(items,v) for v in ids))
    elif kind=="description":
        key=resolve(items,text("item",required=True))
        value=entry["text"]
        if not isinstance(value,str) or len(value)>max(12000,len(items[key].get("note",""))):
            raise ValueError("Description is too long")
        if value!=items[key].get("note",""):
            items[key].update(note=value,updated=now)
            data["history"].insert(0,dict(id=key,title=items[key]["title"],updated=now,
                                          status=items[key]["status"],action="Description edited"))
    elif kind=="replay":
        key=resolve(items,text("item",required=True))
        clip=text("clip")
        if clip and not any(clip in v.get("clips",[]) for v in [items[key],*data.get("threads",{}).get(key,[])]):
            raise ValueError("Choose a clip linked to this task")
        items[key]["replay"]=dict(build=text("build"),steps=text("steps",6000,True),
                                  logs=text("logs",24000),clip=clip,updated=now)
        items[key]["updated"]=now
    elif kind=="health":
        values={key:number(entry.get(key),key) for key in ("fps","memory","errors","size")}
        if all(v is None for v in values.values()):
            raise ValueError("Add at least one measurement")
        studio.setdefault("health",[]).insert(0,dict(build=text("build"),scenario=text("scenario") or "Gameplay",
                                                      updated=now,**values))
    else:
        raise ValueError("Unknown operation")


def apply(root,data,args,now,resolve,change):
    kind=args.command
    if change is not None:
        if change.get("revision")!=data.get("revision"):
            raise ValueError("Board changed. Reopen this editor to use the latest data.")
        edit(data,change["kind"],change,now,resolve)
    elif kind in FORM_KINDS:
        edit(data,kind,vars(args),now,resolve)
    elif kind in ("assets","asset"):
        catalog(root.parent,data.setdefault("studio",{}),args)
    elif kind=="build":
        path=local(root.parent,args.path)
        if path.suffix.lower() not in PLAYABLE or not args.name.strip() or len(args.name)>160:
            raise ValueError("Use a named .exe, .x86_64 or HTML build")
        builds=data.setdefault("studio",{}).setdefault("builds",[])
        if any(b["name"].casefold()==args.name.strip().casefold() for b in builds):
            raise ValueError("Use a unique version name")
        keys=list(dict.fromkeys(resolve(data["items"],v) for v in args.item))
        images=[s["src"] for s in data["shots"] if not keys or s.get("id") in keys][:6]
        size=number(args.size_mb,"size") if args.size_mb is not None else round(path.stat().st_size/1048576,4)
        builds.insert(0,dict(id=uuid.uuid4().hex,name=args.name.strip(),notes=args.notes,items=keys,
                             shots=images,updated=now,size=size,entryOnly=args.size_mb is None,
                             path=path.relative_to(root.parent).as_posix(),digest=digest(path)))
    else:
        return False
    return True

