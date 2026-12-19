"""Visual development handoff: inspect source sheets and draw poses at game scale."""
import json
import shutil
import zipfile

from .production import local_file, require, ident, vec, number
from .tools import record
from .runner import ROOT


def professional_actions(spec):
    """Require an independently planned movement set before production rigging."""
    actions = spec.get("actions")
    require(isinstance(actions, list) and 1 <= len(actions) <= 30,
            "Plan the hero's important actions before rigging.")
    names = set()
    for action in actions:
        require(isinstance(action, dict) and ident(action.get("clip")) and action["clip"] not in names
                and isinstance(action.get("intent"), str) and action["intent"].strip(),
                "Each planned action needs a unique clip name and acting intent.")
        phases = action.get("phases")
        require(isinstance(phases, list) and len(phases) >= 2
                and all(isinstance(phase, dict) and isinstance(phase.get("pose"), str)
                        and phase["pose"].strip() and number(phase.get("time")) and phase["time"] >= 0 for phase in phases)
                and all(a["time"] < b["time"] for a,b in zip(phases, phases[1:])),
                "Plan at least two distinct, ordered timing beats for each important action.")
        names.add(action["clip"])
    return names


def character_review(root, spec, scratch, log):
    from PIL import Image
    from .web import staging_server, chrome_report

    require(spec.get("version") == 1, "Character plan version must be 1.")
    for field in ("name", "role", "personality", "construction", "acting", "animation_method"):
        require(isinstance(spec.get(field), str) and bool(spec[field].strip()), "Missing character planning field: " + field)
    for field in ("gameplay_height", "standing_reference_height"):
        require(number(spec.get(field)) and 16 <= spec[field] <= 2048, "Invalid scale: " + field)
    model = local_file(root, spec.get("model_sheet"), {".png", ".webp", ".jpg", ".jpeg"})
    sheet = local_file(root, spec.get("pose_sheet"), {".png", ".webp"})
    poses = spec.get("poses")
    require(isinstance(poses,list) and 2 <= len(poses) <= 30, "Provide 2–30 planned poses.")
    review = scratch / "character-review"
    review.mkdir()
    with Image.open(model) as image:
        require(min(image.size) >= 256, "Model sheet is too small.")
        image.verify()
    findings = []
    used = set()
    with Image.open(sheet) as image:
        require("A" in image.getbands(), "Key pose sheet must have an alpha channel.")
        alpha = image.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
        for pose in poses:
            require(isinstance(pose, dict) and ident(pose.get("name")) and pose["name"] not in used, "Each pose needs a unique name.")
            used.add(pose["name"])
            rect = pose.get("rect")
            require(vec(rect,4) and all(type(v) is int for v in rect), "Use integer source rectangles.")
            x,y,w,h = rect
            require(x>=0 and y>=0 and w>0 and h>0 and x+w<=image.width and y+h<=image.height, "Pose rectangle lies outside sheet.")
            anchor = pose.get("anchor")
            require(vec(anchor,2) and x<=anchor[0]<=x+w and y<=anchor[1]<=y+h, "Pose anchor must be in its rectangle.")
            require(isinstance(pose.get("intent"),str) and bool(pose["intent"].strip()), "Each pose needs acting intent.")
            box = alpha.crop((x,y,x+w,y+h)).getbbox()
            require(box is not None, "Empty pose: "+pose["name"])
            touches_edge = box[0]==0 or box[1]==0 or box[2]==w or box[3]==h
            findings.append({"id":pose["name"],"passed":not touches_edge,"opaque_bounds":list(box),"intent":pose["intent"]})
    for path, name in ((model,"model"+model.suffix),(sheet,"poses"+sheet.suffix)):
        shutil.copyfile(path,review/name)
    spec = {**spec,"model_sheet":"model"+model.suffix,"pose_sheet":"poses"+sheet.suffix}
    record(review,"plan.json",spec)
    shutil.copyfile(ROOT/"adapters"/"character-review.html",review/"index.html")
    with staging_server(review) as url:
        browser = chrome_report(url,"poses",scratch,log)
    summary = {"checks":findings,"preview":browser,"evidence":"Source bounds and target-scale preview. Character acting, proportions and cleanup require visual review."}
    report = record(scratch,"character-review.json",summary)
    package = scratch/"Character development.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(review.iterdir()):
            archive.write(file,file.name)
    outputs = [("character_model","Character model sheet"+model.suffix,"image",model),
               ("character_poses","Character key poses"+sheet.suffix,"image",sheet),
               ("character_scale","Gameplay scale review.png","image",scratch/"poses.png"),
               ("character_report","Character review.json","report",report),
               ("character_source","Character development.zip","asset",package)]
    if spec.get("registration") is not None:
        from .art_registration import registration_review
        extra, detail = registration_review(root, spec["registration"], scratch)
        outputs.extend(extra)
        findings.extend(detail["checks"])
        summary["registration"] = detail
        record(scratch,"character-review.json",summary)
    if any(not finding["passed"] for finding in findings):
        from .runner import StageError
        raise StageError("Character review failed. Inspect pose boundaries and master registration evidence before production.",outputs,summary)
    return outputs,summary
