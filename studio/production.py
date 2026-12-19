"""Project-local character production and browser verification tools."""
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import uuid
import zipfile

from .runner import ROOT, StudioError, now, StageError
from .tools import command, executable, record

NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")


def local_file(root, value, suffixes=None):
    if not isinstance(value, str):
        raise StudioError("Give a project-relative file path.")
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise StudioError("The input must be a file inside the project source directory.")
    if suffixes and path.suffix.lower() not in suffixes:
        raise StudioError("Unsupported source file type.")
    return path


def load_spec(root, name):
    path = local_file(root, name, {".json"})
    if path.stat().st_size > 5_000_000:
        raise StudioError("Production specifications must be under 5 MB.")
    try:
        payload = json.loads(path.read_text())
    except ValueError as exc:
        raise StudioError("Invalid production JSON.") from exc
    if not isinstance(payload, dict):
        raise StudioError("Expected a JSON object.")
    return payload


def number(value):
    return not isinstance(value, bool) and isinstance(value, (float, int)) and math.isfinite(value)


def require(condition, message):
    if not condition:
        raise StudioError(message)


def vec(value, length):
    return isinstance(value, list) and len(value) == length and all(number(x) for x in value)


def ident(name):
    return isinstance(name, str) and NAME.fullmatch(name)


def valid_rig(raw):
    """Validate topology and motion data without treating format validity as visual approval."""
    require(raw.get("version") == 1, "Rig version must be 1.")
    bones = raw.get("bones")
    require(isinstance(bones, list) and 1 <= len(bones) <= 128, "Provide 1–128 bones.")
    known = set()
    for b in bones:
        require(isinstance(b, dict) and ident(b.get("name")) and b["name"] not in known, "Invalid or duplicate bone name.")
        parent = b.get("parent")
        require(parent in known or parent is None, "List parent bones before children.")
        require(vec(b.get("position"), 2) and number(b.get("rotation", 0)), "Invalid bone transform.")
        known.add(b["name"])
    attachments = raw.get("attachments")
    require(isinstance(attachments,list) and 1 <= len(attachments) <= 200, "Provide attachments with painted images.")
    names = set()
    for part in attachments:
        require(isinstance(part,dict) and ident(part.get("name")) and part["name"] not in names, "Invalid or duplicate attachment name.")
        names.add(part["name"])
        require(isinstance(part.get("image"),str), "Specify the attachment image.")
        vertices, triangles = part.get("vertices"), part.get("triangles")
        require(isinstance(vertices,list) and 3 <= len(vertices) <= 2000, "Invalid mesh vertex count.")
        require(isinstance(triangles,list) and 1 <= len(triangles) <= 4000, "Invalid mesh triangle count.")
        for v in vertices:
            require(isinstance(v,dict) and vec(v.get("position"),2) and vec(v.get("uv"),2), "Invalid mesh vertex.")
            require(all(0 <= value <= 1 for value in v["uv"]), "UV coordinates must be normalized.")
            weights = v.get("weights")
            require(isinstance(weights,dict) and 1 <= len(weights) <= 4 and set(weights) <= known and
                    all(number(w) and w > 0 for w in weights.values()) and
                    abs(sum(weights.values())-1)<.0001, "Each vertex needs normalized weights on 1–4 known bones.")
        for tri in triangles:
            require(isinstance(tri,list) and len(tri)==3 and all(type(v) is int and 0<=v<len(vertices) for v in tri)
                    and len(set(tri))==3, "Triangle contains invalid vertex indices.")
            for field in ("position","uv"):
                a,b,c=(vertices[i][field] for i in tri)
                area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                require(abs(area)>1e-8, "Degenerate triangle in " + part["name"])
    clips = raw.get("clips",{})
    require(isinstance(clips,dict) and clips, "Provide at least one named motion clip.")
    for name, clip in clips.items():
        require(ident(name) and isinstance(clip,dict) and number(clip.get("duration")) and 0<clip["duration"]<=60,
                "Invalid clip duration/name.")
        tracks=clip.get("tracks",{})
        require(isinstance(tracks,dict) and set(tracks)<=known, "Unknown animated bone.")
        for track in tracks.values():
            require(isinstance(track,dict) and set(track)<= {"position","rotation"}, "Unknown animation channel.")
            for channel, frames in track.items():
                require(isinstance(frames,list) and frames, "Each animation track needs keys.")
                previous=-1
                for key in frames:
                    require(isinstance(key,list) and len(key)==2 and number(key[0]) and previous<key[0]<=clip["duration"] and key[0]>=0,
                            "Animation keys must be ordered inside the clip.")
                    require(vec(key[1],2) if channel=="position" else number(key[1]), "Malformed animation key.")
                    previous=key[0]
        events=clip.get("events",[])
        require(isinstance(events,list) and all(isinstance(e,dict) and ident(e.get("name")) and number(e.get("time"))
                and 0<=e["time"]<=clip["duration"] for e in events), "Invalid clip event.")
    return {"bones":len(bones),"attachments":len(attachments),"vertices":sum(len(p["vertices"]) for p in attachments),
            "triangles":sum(len(p["triangles"]) for p in attachments),"clips":list(clips)}


def rig_bundle(root, spec, scratch):
    from PIL import Image
    metrics = valid_rig(spec)
    site = scratch / "rig"
    site.mkdir()
    textures = site / "textures"
    textures.mkdir()
    for attachment in spec["attachments"]:
        path = local_file(root, attachment["image"], {".png",".webp"})
        with Image.open(path) as image:
            require(image.mode=="RGBA" and (image.getchannel("A").getextrema()[0]<255 or attachment.get("opaque_mesh") is True),
                    "Parts require RGBA and transparent pixels unless explicitly marked opaque_mesh.")
            require(image.width*image.height <= 16_777_216, "Attachment exceeds the texture budget.")
            require(image.getchannel("A").getextrema()[1]>0,"Empty attachment.")
            asset = attachment["name"]+".png"
            image.save(textures / asset)
            attachment["image"]="textures/"+asset
    record(site,"rig.json",spec)
    for file in ("runtime.mjs","index.html"):
        shutil.copyfile(ROOT/"adapters"/"rig"/file, site/file)
    package=scratch/"character-rig.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as archive:
        for item in sorted(site.rglob("*")):
            if item.is_file():
                archive.write(item,item.relative_to(site))
    report=record(scratch,"rig-report.json",metrics|{"evidence":"Topology, normalized skin weights, UVs, animation keys and alpha checked. Art and motion require rendered review."})
    return [("character_rig","Character rig and runtime.zip","asset",package),
            ("rig_schema","Rig specification.json","report",site/"rig.json"),
            ("rig_report","Rig validation.json","report",report)],metrics


def blender_export(root, spec, scratch, log):
    from .tools import capabilities
    target=capabilities()["blender"]
    require(target["available"],"Blender is unavailable. Install Blender or set BLENDER_BIN.")
    source=local_file(root,spec.get("source"),{".blend"})
    output=scratch/"character.glb"
    command([target["path"],"--background","--factory-startup","--disable-autoexec",str(source),
             "--python",str(ROOT/"adapters"/"blender_export.py"),"--",str(output)],log,timeout=180)
    require(output.is_file() and output.stat().st_size>100 and output.read_bytes()[:4]==b"glTF",
            "Blender did not create a valid GLB header.")
    return [("glb","Character export.glb","asset",output)],{"evidence":"Blender GLB export present. Review its target runtime and deformation."}


def spine_export(root, spec, scratch, log):
    from .tools import capabilities
    target=capabilities()["spine"]
    require(target["available"],"Spine editor is unavailable. Install and activate the licensed editor, then set SPINE_BIN.")
    source=local_file(root,spec.get("source"),{".spine",".json"})
    project=source
    if source.suffix==".json":
        project=scratch/"character.spine"
        command([target["path"],"-i",str(source),"-o",str(project),"-r","character"],log,timeout=180)
        require(project.is_file(),"Spine import did not produce an editable project.")
    export_dir=scratch/"spine-export"
    export_dir.mkdir()
    command([target["path"],"-i",str(project),"-o",str(export_dir),"-e","json+pack"],log,timeout=180)
    files=list(export_dir.rglob("*"))
    require(any(x.suffix==".json" for x in files) and any(x.suffix==".atlas" for x in files)
            and any(x.suffix==".png" for x in files),"Spine did not emit skeleton JSON, atlas, and texture.")
    package=scratch/"spine-export.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            if file.is_file():
                archive.write(file,file.relative_to(export_dir))
    outputs=[("spine_runtime","Spine runtime assets.zip","asset",package)]
    if project!=source:
        outputs.append(("spine_source","Editable Spine project.spine","asset",project))
    return outputs,{"evidence":"Editor export files present. Licensed runtime playback requires separate review."}


def produce(studio, project, operation, specification):
    """Execute a versioned auxiliary tool without approving a production stage."""
    root=studio.project_path(project)/"source"
    require(operation in {"build_rig","blender_export","spine_export","blender_author","rigby_author","opentoonz_render","synfig_render","browser_route","render_rig","character_review","speech_generate"},"Unknown tool operation.")
    task="audio" if operation=="speech_generate" else "capture" if operation in {"opentoonz_render","synfig_render"} else "art" if operation=="character_review" else "rig" if operation in {"build_rig","blender_export","spine_export","blender_author","rigby_author","render_rig"} else "playtest"
    run=uuid.uuid4().hex
    scratch=studio.project_path(project)/"runs"/run
    log=scratch/"tool.log"
    with studio.connection(write=True) as db:
        project_row=studio._project(db,project)
        studio._recover(db,project)
        require(not project_row["paused"],"Resume the project before running tools.")
        require(not studio.has_active_run(db,project),"A task is already running for this project.")
        spec=load_spec(root,specification)
        scratch.mkdir(parents=True)
        db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?)",(run,project,task,"running",now(),None,os.getpid(),"{}"))
        studio._event(db,project,task,run,"running",f"{operation} started.")
    outputs=[]
    try:
        if operation=="speech_generate":
            from .voiceover import speech_generate
            outputs,details=speech_generate(root,spec,scratch,log)
        elif operation=="character_review":
            from .character import character_review
            outputs,details=character_review(root,spec,scratch,log)
        elif operation=="build_rig":
            outputs,details=rig_bundle(root,spec,scratch)
        elif operation=="render_rig":
            outputs,details=render_rig(root,spec,scratch,log)
        elif operation=="browser_route":
            outputs,details=browser_route(root,spec,scratch,log)
        elif operation in {"opentoonz_render","synfig_render"}:
            from .cinematics import render_cinematic
            outputs,details=render_cinematic(root,spec,scratch,log,operation.removesuffix("_render"))
        elif operation=="rigby_author":
            from .animation_editors import rigby_author
            outputs,details=rigby_author(root,spec,scratch,log)
        elif operation=="blender_author":
            from .animation_editors import blender_author
            outputs,details=blender_author(root,spec,scratch,log)
        elif operation=="blender_export":
            outputs,details=blender_export(root,spec,scratch,log)
        else:
            outputs,details=spine_export(root,spec,scratch,log)
        status="validated"
        message="Tool completed. Review the resulting artifacts."
    except StageError as exc:
        status="failed";message=str(exc);outputs=exc.outputs;details=exc.report
    except Exception as exc:
        status="failed";message=str(exc);details={}
    details.update(operation=operation,message=message,specification=specification)
    if log.is_file():outputs.append(("log","Tool log.txt","log",log))
    with studio.connection(write=True) as db:
        artifacts=[studio._store(db,project,run,task,role,name,kind,path) for role,name,kind,path in outputs]
        db.execute("UPDATE runs SET status=?,finished=?,details=? WHERE id=?",(status,now(),json.dumps(details),run))
        studio._event(db,project,task,run,status,message)
    return {"run":run,"status":status,"artifacts":artifacts,**details}


def render_rig(root,spec,scratch,log):
    from .web import staging_server, chrome_report, movie_frames, motion_sheet
    outputs,details=rig_bundle(root,spec,scratch)
    with staging_server(scratch/"rig") as url:
        result=chrome_report(url,"poses",scratch,log)
        report=record(scratch,"pose-report.json",result)
        outputs.append(("pose_report","Rendered pose report.json","report",report))
        outputs.append(("pose_frame","Rendered character.png","image",scratch/"poses.png"))
        if not all(check["passed"] for check in result["checks"]):
            raise StageError("The rendered rig checks failed.",outputs,result)
        seconds=max(3,min(25,math.ceil(sum(clip["duration"] for clip in spec["clips"].values()))))
        chrome_report(url,"character",scratch,log,seconds)
    clip=movie_frames(scratch,"character",log)
    sheet=motion_sheet(scratch,"character",clip,log,seconds)
    outputs.extend([("rig_animation","Character animation.mp4","video",clip),
                    ("rig_contact_sheet","Character contact sheet.jpg","image",sheet)])
    return outputs,details|{"checks":result["checks"],"evidence":"Actual browser-rendered weighted mesh and animated clip study. Visual approval remains pending."}


def browser_route(root,spec,scratch,log):
    from .web import staging_server,package_game
    route_file=record(scratch,"route.json",spec)
    require(isinstance(spec.get("steps"),list) and 1<=len(spec["steps"])<=100,"Provide 1–100 browser route steps.")
    bundle,_,_=package_game(root/"game",scratch)
    with staging_server(bundle) as url:
        raw=command([executable("node"),str(ROOT/"adapters"/"browser.mjs"),executable("chrome"),url,
                     "route",str(scratch),str(route_file)],log,timeout=180)
    line=next((line for line in reversed(raw.splitlines()) if line.startswith("WEB_REPORT ")),None)
    require(line is not None,"The route produced no browser report.")
    result=json.loads(line.removeprefix("WEB_REPORT "))
    path=record(scratch,"route-report.json",result)
    outputs=[("browser_route","Independent browser route.json","report",path)]
    for frame in sorted(scratch.glob("route-*.png")):
        outputs.append(("route_frame",frame.name,"image",frame))
    if result.get("motion_samples"):
        from PIL import Image, ImageDraw, ImageOps
        for sequence in result["motion_samples"]:
            frames = sequence["frames"]
            columns, cell_width, cell_height = 4, 320, 230
            rows = (len(frames) + columns - 1) // columns
            sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), "#171b25")
            draw = ImageDraw.Draw(sheet)
            for index, frame in enumerate(frames):
                x, y = index % columns * cell_width, index // columns * cell_height
                with Image.open(scratch / frame["file"]) as image:
                    thumb = ImageOps.contain(image.convert("RGB"), (cell_width - 8, cell_height - 28))
                    sheet.paste(thumb, (x + (cell_width - thumb.width) // 2, y + 22))
                draw.text((x + 8, y + 4), f'{frame["elapsed_ms"]} ms', fill="white")
            file = scratch / f'motion-{sequence["step"]:03d}-{sequence["case"]}.jpg'
            sheet.save(file, quality=92)
            outputs.append(("motion_contact_sheet", sequence["case"] + " — sampled motion.jpg", "image", file))
    recording = result.get("recording")
    if recording and len(recording["frames"]) >= 2:
        frames = recording["frames"]
        sequence = scratch / "live-frames" / "frames.txt"
        lines = []
        for current, following in zip(frames, frames[1:]):
            lines.append(f"file {current['file']}")
            lines.append(f"duration {(following['elapsed_ms']-current['elapsed_ms'])/1000:.3f}")
        last_file = f"file {frames[-1]['file']}"
        tail = (recording["duration_ms"] - frames[-1]["elapsed_ms"]) / 1000
        lines.append(last_file)
        if tail > 0:
            lines.extend((f"duration {tail:.3f}", last_file))
        sequence.write_text("\n".join(lines) + "\n")
        movie = scratch / "live-motion.mp4"
        command([executable("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error",
                 "-f", "concat", "-safe", "1", "-i", str(sequence), "-vf",
                 "fps=30,pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p",
                 "-c:v", "libx264", "-movflags", "+faststart", str(movie)], log, timeout=60)
        outputs.append(("live_motion", "Live browser action.mp4", "video", movie))
        shutil.rmtree(sequence.parent)
    if not all(check["passed"] for check in result["checks"]):
        raise StageError("Browser assertions failed.",outputs,result)
    return outputs,result
