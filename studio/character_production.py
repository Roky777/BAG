"""Check the selected character workflow and keep the art targets tied to gameplay."""
from pathlib import PurePosixPath

from .production import ident, load_spec, local_file, number, require
from .runner import read_digest

ART_SOURCES = {".kra", ".ora", ".psd", ".blend", ".afdesign", ".clip", ".xcf", ".aseprite"}
RIG_TOOL = {"rigby": "rigby2d", "native_rig": "native_rig", "blender": "blender", "spine": "spine"}
RUNTIME_TOOLS = {"node", "chrome", "ffmpeg"}
ADAPTER = {"rigby": "rigby_author", "native_rig": "render_rig", "blender": "blender_author",
           "spine": "spine_export"}


def enabled(plan):
    return plan.get("animation_quality") == "production" and plan["design"]["kind"] == "character"


def validate_recipe(plan, available=None):
    if not enabled(plan):
        return
    recipe = plan.get("character_production")
    require(isinstance(recipe, dict), "Specify character_production in the production plan.")
    representation = recipe.get("representation")
    require(representation in ("layered_2d", "mesh_3d"), "Choose layered_2d or mesh_3d for the hero.")
    method = plan["animation"]["method"]
    supported = {"layered_2d": {"rigby", "spine", "native_rig"}, "mesh_3d": {"blender"}}
    require(method in supported[representation], "Use Rigby2D, Spine or the native rig for layered_2d, and Blender for mesh_3d.")
    for field in ("art_source", "art_editor", "runtime"):
        require(isinstance(recipe.get(field), str) and recipe[field].strip(),
                "Specify character_production." + field + ".")
    suffix = PurePosixPath(recipe["art_source"]).suffix.lower()
    require(suffix == ".blend" if representation == "mesh_3d" else suffix in ART_SOURCES - {".blend"},
            "Supply a native editable character art file for the chosen representation.")
    require(plan.get("motion_review") is not None, "Plan the independent gameplay review before rigging.")
    if available is not None:
        required = RUNTIME_TOOLS | {RIG_TOOL[method]}
        missing = sorted(tool for tool in required if not available.get(tool, {}).get("available"))
        require(not missing, "Install or configure the selected tools, or revise the plan: " + ", ".join(missing))


def handoff(source, project, plan):
    recipe = plan["character_production"]
    motion = plan["animation"]
    chosen = motion["method"]
    adapter = ADAPTER[chosen]
    if chosen == "blender" and (source / motion["source"]).is_file():
        if load_spec(source, motion["source"]).get("source"):
            adapter = "blender_export"
    return {
        "art": {"editor": recipe["art_editor"], "editable_source": recipe["art_source"],
                "review": ["turnaround and expression range", "key poses at the intended gameplay camera"]},
        "rig": {"tool": RIG_TOOL[chosen], "runtime": recipe["runtime"], "reason": motion["reason"],
                "produce": ["python3", "studioctl.py", "produce", project, adapter, motion["source"]],
                "integration": motion["integration"]},
        "review": {"tools": sorted(RUNTIME_TOOLS),
                   "stages": [["python3", "studioctl.py", "run", project, task]
                              for task in ("rig", "capture", "playtest", "release")],
                   "assessment": "production/animation-assessment.json"},
    }


def approved_poses(source, plan, character):
    """Validate and fingerprint the independent action drawings at the design gate."""
    from PIL import Image
    from .character import professional_actions

    clips = professional_actions(character)
    artwork = local_file(source, plan["character_production"]["art_source"], ART_SOURCES)
    cases = plan["motion_review"]["cases"]
    require(all(isinstance(case.get("clip"), str) and case["clip"] in clips for case in cases),
            "Link every gameplay motion case to an authored clip.")
    require({case["clip"] for case in cases} == clips,
            "Plan a real-input gameplay motion case for every required clip.")
    for case in cases:
        criteria = case["criteria"]
        require({"silhouette", "timing", "transitions", "acting"} <= set(criteria),
                "Describe the body pose, timing, transition and acting for each motion case.")
        contacts = case.get("contacts", [])
        require(isinstance(contacts, list) and all(ident(channel) for channel in contacts)
                and len(set(contacts)) == len(contacts), "List distinct live contact channels for each case.")
        require(bool(contacts) == ("contact" in criteria),
                "Contact criteria and measured channels must be planned together.")
        require(bool(contacts) or (isinstance(case.get("contact_exemption"), str)
                and case["contact_exemption"].strip()), "Explain why this action has no held contact.")
    targets = []
    seen = set()
    for action in character["actions"]:
        beats = [phase for phase in action["phases"] if phase.get("target_image") is not None]
        require(len(beats) >= 2, action["clip"] + " needs at least two independently authored pose targets.")
        for phase in beats:
            image = local_file(source, phase["target_image"], {".png", ".webp"})
            with Image.open(image) as art:
                require("A" in art.getbands() and art.getchannel("A").getextrema() == (0, 255)
                        and 16 <= min(art.size) <= max(art.size) <= 4096,
                        "Use transparent, opaque-subject action drawings of at most 4096 px.")
            digest = read_digest(image)
            require(digest not in seen, "Each approved beat needs a distinct action drawing.")
            seen.add(digest)
            targets.append({"clip": action["clip"], "time": phase["time"],
                            "pose": phase["pose"], "image": phase["target_image"], "digest": digest})
    return {"art": read_digest(artwork), "targets": targets}


def verify_pose_targets(source, approved, review):
    """Use the approved independent drawings and exact sample time in the live rig review."""
    require(isinstance(review, dict) and isinstance(review.get("pose_targets"), list),
            "Configure pose targets in the rig authoring specification.")
    staged = set()
    for target in review["pose_targets"]:
        require(isinstance(target, dict) and ident(target.get("clip")) and number(target.get("time")),
                "Rig pose targets need a clip, time and source drawing.")
        image = local_file(source, target.get("image"), {".png", ".webp"})
        staged.add((target["clip"], target["time"], read_digest(image)))
    missing = [f'{t["clip"]} {t["time"]}s' for t in approved["targets"]
               if (t["clip"], t["time"], t["digest"]) not in staged]
    require(not missing, "Rig review is missing approved pose targets: " + ", ".join(missing))


def verify_visual_assessment(source, run, groups, criteria):
    """Require a visual assessment tied to this capture, independent of automated gates."""
    require((source / "production/animation-assessment.json").is_file(),
            "Complete the capture’s Animation assessment template and save it as production/animation-assessment.json.")
    review = load_spec(source, "production/animation-assessment.json")
    require(review.get("run") == run, "Record the visual assessment against this exact capture run.")
    items = review.get("cases")
    require(isinstance(items, list), "Record visual findings for each case.")
    samples = {sequence["case"]: sequence["frames"]
               for group in groups for sequence in group["samples"]}
    reviewed = set()
    for item in items:
        require(isinstance(item, dict) and ident(item.get("case")) and item["case"] in samples
                and item["case"] not in reviewed, "Use each captured visual case once.")
        case = item["case"]
        require(item.get("decision") == "pass", f"Fix and recapture the visual issue in {case}.")
        findings = item.get("findings")
        require(isinstance(findings, dict) and set(findings) == set(criteria[case])
                and all(isinstance(note, str) and note.strip() for note in findings.values()),
                f"Describe the visible result for each review criterion in {case}.")
        require(type(item.get("elapsed_ms")) is int and
                any(frame["elapsed_ms"] == item["elapsed_ms"] for frame in samples[case]),
                f"Use a measured sample timestamp from {case}.")
        reviewed.add(case)
    require(reviewed == samples.keys(), "Visually assess every captured motion case before approval.")
