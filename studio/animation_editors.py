"""Author and inspect editable skeletal characters with real animation editors."""
import json
import shutil
import struct

from .production import local_file, number, require, valid_rig, rig_bundle, vec
from .runner import ROOT, StageError
from .tools import capabilities, command, record


def glb_metadata(path):
    with path.open("rb") as stream:
        magic,version,length=struct.unpack("<4sII",stream.read(12))
        require(magic==b"glTF" and version==2 and length==path.stat().st_size,"Invalid glTF binary header.")
        size,kind=struct.unpack("<I4s",stream.read(8))
        require(kind==b"JSON" and 0<size<=length-20,"Invalid glTF JSON chunk.")
        data=json.loads(stream.read(size))
    return {"skins":len(data.get("skins",[])),"joints":sum(len(s["joints"]) for s in data.get("skins",[])),
            "meshes":len(data.get("meshes",[])),"animations":[a.get("name") for a in data.get("animations",[])],
            "textures":len(data.get("textures",[]))}


def blender_author(root, spec, scratch, log):
    editor=capabilities()["blender"]
    require(editor["available"],"Install Blender LTS or configure BLENDER_BIN before authoring.")
    rig=spec
    if "rig" in spec:
        from .production import load_spec
        rig=load_spec(root,spec["rig"])
    metrics=valid_rig(rig)
    staged=scratch/"source"
    staged.mkdir()
    # Reuse the existing validation and packaging of original individual part textures.
    rig_bundle(root,rig,staged)
    command([editor["path"],"--background","--factory-startup","--disable-autoexec","--python-exit-code","1",
             "--python",str(ROOT/"adapters/blender_author.py"),"--",str(staged/"rig/rig.json"),str(scratch)],log,timeout=240)
    project=scratch/"character.blend"
    glb=scratch/"character.glb"
    preview=scratch/"character-preview.png"
    require(project.is_file() and glb.is_file() and preview.is_file(),"Blender did not produce all authoring artifacts.")
    metadata=glb_metadata(glb)
    outputs=[("blender_source","Editable Blender character.blend","asset",project),
             ("glb","Animated character.glb","asset",glb),("blender_pose","Blender posed character.png","image",preview)]
    checks=[{"id":"weighted_armature","passed":metadata["skins"]>0 and metadata["joints"]>=metrics["bones"]},
            {"id":"named_animation_clips","passed":set(metrics["clips"])<=set(metadata["animations"])},
            {"id":"painted_meshes","passed":metadata["meshes"]>=metrics["attachments"] and metadata["textures"]>0}]
    report={"checks":checks,"glb":metadata,"source":metrics,
            "evidence":"Blender created an editable armature, weighted textured meshes, animation actions, GLB and rendered pose."}
    browser_outputs,browser=blender_browser_preview(glb,scratch,log)
    outputs.extend(browser_outputs)
    report["browser"]=browser
    checks.extend(browser["checks"])
    outputs.append(("blender_author_report","Blender authoring report.json","report",record(scratch,"authoring.json",report)))
    if not all(check["passed"] for check in checks):
        raise StageError("Blender export did not retain required rig or motion data.",outputs,report)
    return outputs,report


def rigby_location():
    import os
    from pathlib import Path
    return Path(os.getenv("RIGBY2D_ROOT",str(ROOT/".tools/rigby2d"))).expanduser().resolve()


def rigby_call(log,*args):
    from .tools import executable
    tool=rigby_location()/"bin/rigby.js"
    require(tool.is_file(),"Install the pinned Rigby2D source or configure RIGBY2D_ROOT.")
    output=command([executable("node"),str(tool),*map(str,args),"--json"],log,timeout=180)
    try:
        return json.loads(output.split("\n",1)[1])
    except ValueError as exc:
        raise ValueError("Rigby2D did not produce JSON output.") from exc


def native_to_rigby(root,spec,folder):
    """Translate game-space mesh and bone data to the Spine-compatible interchange format."""
    import math
    from PIL import Image
    from .tools import record
    valid_rig(spec)
    images=folder/"images"
    images.mkdir(parents=True)
    bones=[]
    world={}
    indices={}
    for index,bone in enumerate(spec["bones"]):
        name=bone["name"]
        parent=bone.get("parent")
        x,y=bone["position"]
        rot=bone.get("rotation",0)
        entry={"name":name,"x":x,"y":-y,"rotation":-math.degrees(rot)}
        if parent:
            entry["parent"]=parent
            px,py,pr=world[parent]
            x,y=px+math.cos(pr)*x-math.sin(pr)*y,py+math.sin(pr)*x+math.cos(pr)*y
            rot+=pr
        bones.append(entry)
        world[name]=x,y,rot
        indices[name]=index
    slots=[]
    skin={}
    for part in spec["attachments"]:
        name=part["name"]
        with Image.open(local_file(root,part["image"],{".png",".webp"})) as image:
            require(image.mode=="RGBA","Rig parts require an RGBA source image.")
            image.save(images/(name+".png"))
            width,height=image.size
        slots.append({"name":name,"bone":bones[0]["name"],"attachment":name})
        vertices=[]
        for v in part["vertices"]:
            vertices.append(len(v["weights"]))
            for bone,weight in v["weights"].items():
                x,y,r=world[bone]
                dx,dy=v["position"][0]-x,v["position"][1]-y
                lx=math.cos(r)*dx+math.sin(r)*dy
                ly=-math.sin(r)*dx+math.cos(r)*dy
                vertices.extend([indices[bone],lx,-ly,weight])
        skin[name]={name:{"type":"mesh","path":name,"uvs":[n for v in part["vertices"] for n in v["uv"]],
                      "triangles":[n for tri in part["triangles"] for n in tri],"vertices":vertices,"width":width,"height":height}}
    animations={}
    events={}
    setup={b["name"]:b for b in spec["bones"]}
    for name,clip in spec["clips"].items():
        timelines={}
        for bone,track in clip["tracks"].items():
            values={}
            if "rotation" in track:
                frames=[{"time":t,"value":-math.degrees(v-setup[bone].get("rotation",0))} for t,v in track["rotation"]]
                if frames[-1]["time"]<clip["duration"]:
                    frames.append({**frames[-1],"time":clip["duration"]})
                values["rotate"]=frames
            if "position" in track:
                x,y=setup[bone]["position"]
                frames=[{"time":t,"x":v[0]-x,"y":y-v[1]} for t,v in track["position"]]
                if frames[-1]["time"]<clip["duration"]:
                    frames.append({**frames[-1],"time":clip["duration"]})
                values["translate"]=frames
            timelines[bone]=values
        for e in clip.get("events",[]):
            events[e["name"]]={}
        animations[name]={"bones":timelines,"events":clip.get("events",[])}
    data={"skeleton":{"spine":"4.2.00","images":"images/","fps":60},"bones":bones,"slots":slots,
          "skins":[{"name":"default","attachments":skin}],"events":events,"animations":animations}
    return record(folder,"source.json",data)



def compare_rigby_export(project,exported,inspection,log):
    """Compare evaluated editor poses and runtime export at fixed action times."""
    import math
    max_position=0
    max_rotation=0
    matched_slots=True
    samples=0
    for clip in inspection["animations"]:
        for fraction in (0,.25,.5,.75,1):
            time=clip["duration"]*fraction
            a=rigby_call(log,"pose",project,"--animation",clip["name"],"--time",time)
            b=rigby_call(log,"pose",exported,"--animation",clip["name"],"--time",time)
            require([bone["name"] for bone in a["bones"]]==[bone["name"] for bone in b["bones"]],
                    "Rigby2D export changed the skeleton hierarchy.")
            for old,new in zip(a["bones"],b["bones"]):
                max_position=max(max_position,math.hypot(old["x"]-new["x"],old["y"]-new["y"]))
                max_rotation=max(max_rotation,abs((old["rotation"]-new["rotation"]+180)%360-180))
            matched_slots &= a["slots"]==b["slots"] and a["drawOrder"]==b["drawOrder"] and a["eventsUpToTime"]==b["eventsUpToTime"]
            samples+=1
    return {"samples":samples,"max_position_delta":max_position,"max_rotation_delta_degrees":max_rotation,
            "checks":[{"id":"roundtrip_pose_motion","passed":max_position<=.1 and max_rotation<=.2},
                      {"id":"roundtrip_attachments_events","passed":matched_slots}]}


def rigby_review_settings(spec, inspection, exported):
    """Resolve production review cases against the actual exported rig."""
    review = spec.get("review", {})
    require(isinstance(review, dict), "Rigby2D review must be an object.")
    durations = {clip["name"]: clip["duration"] for clip in inspection["animations"]}
    bones = {bone["name"] for bone in exported["bones"]}
    transitions = review.get("transitions", [])
    contacts = review.get("contacts", [])
    require(isinstance(transitions, list) and isinstance(contacts, list),
            "Rigby2D review transitions and contacts must be arrays.")
    for item in transitions:
        require(isinstance(item, dict), "Each Rigby2D transition must be an object.")
        source, target, at, mix = (item.get(key) for key in ("from", "to", "at", "mix"))
        require(isinstance(source, str) and source in durations
                and isinstance(target, str) and target in durations
                and number(at) and 0 <= at <= durations[source] and number(mix) and 0 < mix <= 5,
                "Rigby2D transitions need exported clip names, a valid source time, and a mix of up to five seconds.")
    for item in contacts:
        require(isinstance(item, dict), "Each Rigby2D contact must be an object.")
        clip, anchor, target, start, end, tolerance = (
            item.get(key) for key in ("clip", "anchor", "target", "start", "end", "tolerance"))
        require(isinstance(clip, str) and clip in durations and isinstance(anchor, str) and anchor in bones
                and vec(target, 2) and number(start) and number(end) and 0 <= start <= end <= durations[clip]
                and number(tolerance) and tolerance > 0,
                "Rigby2D contacts need an exported clip and bone, a fixed target, a valid time range, and a positive tolerance.")
    result = {"transitions": transitions, "contacts": contacts}
    if "motion" in review:
        cases = review["motion"]
        require(isinstance(cases, list) and 1 <= len(cases) <= 100, "Provide 1–100 motion review cases.")
        ids = set()
        for item in cases:
            require(isinstance(item, dict), "Each motion case must be an object.")
            name, clip, anchor, metric, start, end, limit = (
                item.get(key) for key in ("id", "clip", "anchor", "metric", "start", "end", "limit"))
            require(isinstance(name, str) and name.strip() and name not in ids
                    and isinstance(clip, str) and clip in durations and isinstance(anchor, str) and anchor in bones
                    and metric in ("minimum_travel", "maximum_speed", "loop_gap", "maximum_separation", "minimum_separation")
                    and number(start) and number(end) and 0 <= start < end <= durations[clip]
                    and number(limit) and limit >= 0,
                    "Motion cases need unique IDs, valid exported clip/bone and time interval, metric, and nonnegative limit.")
            if metric.endswith("separation"):
                target = item.get("other")
                require(isinstance(target, str) and target in bones and target != anchor,
                        "A separation case requires a distinct second bone.")
            ids.add(name)
        result["motion"] = cases
    if "pose_targets" in review:
        targets = review["pose_targets"]
        require(isinstance(targets, list) and 1 <= len(targets) <= 30, "Provide 1–30 independent pose targets.")
        ids = set()
        for item in targets:
            require(isinstance(item, dict), "Every pose target must be an object.")
            name, clip, time, image = (item.get(key) for key in ("id", "clip", "time", "image"))
            require(isinstance(name, str) and name.strip() and name not in ids
                    and isinstance(clip, str) and clip in durations and number(time) and 0 <= time <= durations[clip]
                    and isinstance(image, str) and image.strip(),
                    "Pose targets need unique IDs, an exported clip, time and transparent reference image.")
            ids.add(name)
        result["pose_targets"] = targets
    return result


def export_rigby(root,spec,scratch,log):
    from .production import load_spec
    project=scratch/"character.rigby"
    if "rig" in spec or spec.get("version")==1 and "bones" in spec:
        rig=load_spec(root,spec["rig"]) if "rig" in spec else spec
        source=native_to_rigby(root,rig,scratch/"interchange")
        rigby_call(log,"convert",source,project)
    else:
        source=local_file(root,spec.get("source"),{".psd",".rigby",".json",".skel"})
        if source.suffix==".psd":
            args=["autorig",source,"--out",project,"--meshes","all"]
            for key,value in spec.get("roles",{}).items():
                args.extend(["--role",f"{key}={value}"])
            for key,value in spec.get("sides",{}).items():
                args.extend(["--side",f"{key}={value}"])
            rigby_call(log,*args)
        elif source.suffix==".rigby":
            shutil.copyfile(source,project)
        else:
            rigby_call(log,"convert",source,project)
    edits=spec.get("edits",[])
    if edits:
        require(isinstance(edits,list),"Rigby2D atomic edits must be an array.")
        payload=record(scratch,"edits.json",{"path":str(project),"operations":edits})
        rigby_call(log,"call","batch_edit","--args-file",payload)
    require(project.is_file(),"Rigby2D did not create an editable project.")
    validation=rigby_call(log,"validate",project)
    inspection=rigby_call(log,"inspect",project)
    site=scratch/"web"
    site.mkdir()
    rigby_call(log,"export",project,"--format","json","--out",site/"character.json")
    exported=json.loads((site/"character.json").read_text())
    require(exported.get("bones") and exported.get("animations"),"Author named action animations before exporting a game character.")
    return project,site,validation,inspection,exported


def rigby_author(root,spec,scratch,log):
    from .web import staging_server,chrome_report,movie_frames,motion_sheet
    import math
    project,site,validation,inspection,exported=export_rigby(root,spec,scratch,log)
    review = rigby_review_settings(spec, inspection, exported)
    roundtrip=compare_rigby_export(project,site/"character.json",inspection,log)
    require(all(c["passed"] for c in roundtrip["checks"]),"Export changed evaluated poses or animation events. Inspect the tool log.")
    vendor=site/"vendor"
    vendor.mkdir()
    tool=rigby_location()
    shutil.copytree(tool/"src/core",vendor/"core")
    (vendor/"webgl").mkdir()
    shutil.copyfile(tool/"src/webgl/renderer.js",vendor/"webgl/renderer.js")
    for filename in ("LICENSE-MIT","LICENSE-APACHE"):
        shutil.copyfile(tool/filename,vendor/filename)
    for filename in ("index.html","runtime.mjs","mesh-review.mjs"):
        shutil.copyfile(ROOT/"adapters/rigby"/filename,site/filename)
    from PIL import Image
    targets = review.get("pose_targets", [])
    if targets:
        target_directory = site / "pose-targets"
        target_directory.mkdir()
        staged = []
        for index, target in enumerate(targets):
            source = local_file(root, target["image"], {".png", ".webp"})
            with Image.open(source) as reference:
                require("A" in reference.getbands() and reference.getchannel("A").getextrema() == (0, 255),
                        "Pose target must include an opaque character and transparent background.")
                require(reference.width <= 4096 and reference.height <= 4096, "Pose target is too large.")
                destination = target_directory / f"{index}.png"
                reference.convert("RGBA").save(destination)
            staged.append({**target, "image": destination.relative_to(site).as_posix()})
        review = {**review, "pose_targets": staged}
    review_path = record(site, "review.json", review)
    outputs=[("rigby_source","Editable character.rigby","asset",project)]
    with staging_server(site) as url:
        checked=chrome_report(url+"?review","poses",scratch,log)
        outputs.append(("rigby_pose","Rigby2D browser pose.png","image",scratch/"poses.png"))
        report={"inspection":inspection,"validation":validation,**checked,"roundtrip":roundtrip,
                "review_settings":review}
        if not all(check["passed"] for check in checked["checks"]):
            outputs.append(("rigby_report","Rigby2D authoring report.json","report",
                            record(scratch,"rigby-report.json",report)))
            raise StageError("Rigby2D browser playback failed. Review the pose and authoring report.",outputs,report)
        seconds=max(3,min(12,math.ceil(sum(a.get("duration",1) for a in inspection.get("animations",[])))))
        chrome_report(url,"character",scratch,log,seconds)
    review_path.unlink()
    if targets:
        shutil.rmtree(target_directory)
    movie=movie_frames(scratch,"character",log)
    sheet=motion_sheet(scratch,"character",movie,log,seconds)
    outputs.extend([("rigby_motion","Rigby2D live animation.mp4","video",movie),("rigby_contact_sheet","Rigby2D motion review.jpg","image",sheet)])
    import zipfile
    package=scratch/"rigby-web.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(site.rglob("*")):
            if file.is_file(): archive.write(file,file.relative_to(site))
    report["evidence"]="Rigby2D CLI authored and exported the rig. The WebGL runtime sampled the rig and played its curves."
    report["checks"].extend(roundtrip["checks"])
    outputs.extend([("rigby_runtime","Rigby2D web runtime and skeletal assets.zip","asset",package),
                    ("rigby_report","Rigby2D authoring report.json","report",record(scratch,"rigby-report.json",report))])
    return outputs,report


def blender_browser_preview(glb,scratch,log):
    from .web import staging_server,chrome_report,movie_frames,motion_sheet
    import zipfile
    site=scratch/"gltf-web"
    site.mkdir()
    source=ROOT/"node_modules/three"
    require((source/"build/three.module.js").is_file(),"Install browser runtime dependencies with npm ci.")
    shutil.copyfile(glb,site/"character.glb")
    shutil.copyfile(ROOT/"adapters/gltf/index.html",site/"index.html")
    for name in ("build/three.module.js","build/three.core.js","examples/jsm/loaders/GLTFLoader.js",
                 "examples/jsm/utils/BufferGeometryUtils.js","examples/jsm/utils/SkeletonUtils.js","LICENSE"):
        path=site/"vendor"/name
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/name,path)
    with staging_server(site) as url:
        report=chrome_report(url,"poses",scratch,log)
        if all(check["passed"] for check in report["checks"]):
            chrome_report(url,"character",scratch,log,3)
    outputs=[("gltf_pose","GLTF live browser pose.png","image",scratch/"poses.png")]
    if all(check["passed"] for check in report["checks"]):
        movie=movie_frames(scratch,"character",log)
        sheet=motion_sheet(scratch,"character",movie,log,3)
        outputs.extend([("gltf_motion","GLTF live browser animation.mp4","video",movie),
                        ("gltf_sheet","GLTF motion review.jpg","image",sheet)])
    package=scratch/"glb-web.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as out:
        for file in sorted(site.rglob("*")):
            if file.is_file():out.write(file,file.relative_to(site))
    outputs.append(("gltf_runtime","GLB web review and runtime.zip","asset",package))
    return outputs,report
