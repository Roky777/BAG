"""Review a difficult game action before character art and rig production."""
import hashlib
import json
import math
from pathlib import PurePosixPath

from .production import browser_route, ident, load_spec, local_file, require
from .runner import StageError, read_digest
from .tools import record

PLAN = "production/pipeline.json"
ASSESSMENT = "production/blocking-assessment.json"
CRITERIA = {
    "silhouette": "At normal gameplay size, is the action readable against the scene?",
    "weight": "Do body movement, contact, and recovery convey the intended physical behavior?",
    "timing": "Do the setup, action, impact, and recovery have the intended rhythm?",
    "transition": "Does the action flow into and out of normal player control?",
    "acting": "Do attitude, gaze, or body language communicate the intended reaction?",
    "responsiveness": "Does the first visible response land when the input calls for it?",
}
FIX_AREAS = ("pose", "timing", "art", "rig", "integration", "camera")
INPUTS = {"key_down", "click", "pointer_down"}
OBSERVATIONS = {"assert_visible", "assert_text", "assert_contacts"}


def blocking_path(plan):
    design = plan.get("design")
    if not isinstance(design, dict) or design.get("kind") != "character":
        return None
    path = plan.get("blocking")
    if plan.get("version") == 2 or "blocking" in plan:
        member = PurePosixPath(path) if isinstance(path, str) else PurePosixPath()
        require(len(member.parts) > 1 and member.parts[0] == "production"
                and member.suffix == ".json" and ".." not in member.parts and "\\" not in str(member),
                "Name a playable blocking specification under production/ in the pipeline plan.")
        return path
    return None


def blocking_inputs(source):
    plan = load_spec(source, PLAN)
    path = blocking_path(plan)
    if path is None:
        return None
    spec = load_spec(source, path)
    action = spec.get("action")
    require(ident(action), "Name the difficult gameplay action in the blocking specification.")
    for field in ("intent", "camera"):
        require(isinstance(spec.get(field), str) and bool(spec[field].strip()),
                "Describe the action's " + field + " in the blocking specification.")
    route_name = spec.get("route")
    require(isinstance(route_name, str) and route_name.strip(), "Name the blocking browser route.")
    route_file = local_file(source, route_name, {".json"})
    route = load_spec(source, route_name)
    steps = route.get("steps")
    require(isinstance(steps, list) and 1 <= len(steps) <= 100
            and all(isinstance(step, dict) and isinstance(step.get("action"), str) for step in steps),
            "Provide 1–100 blocking browser route steps.")
    trigger = next((i for i, step in enumerate(steps) if step["action"] in INPUTS), len(steps))
    require(any(step["action"] == "motion_samples" and step.get("case") == action
                for step in steps[trigger + 1:]),
            "Trigger the action with real input, then capture motion_samples named for that action.")
    require(any(step["action"] in OBSERVATIONS for step in steps[trigger + 1:]),
            "Assert an observable action outcome after player input.")
    sources = [path, read_digest(local_file(source, path, {".json"})), spec["route"], read_digest(route_file)]
    fingerprint = hashlib.sha256(json.dumps(sources).encode()).hexdigest()
    return spec, route, fingerprint


def run_blocking(source, scratch, log, inputs):
    from .pipeline import game_fingerprint

    spec, route, fingerprint = inputs
    game = source / "game"
    game_before = game_fingerprint(game)
    output_path = scratch / "Browser game.zip"
    details = {
        "blocking_fingerprint": fingerprint,
        "blocking_game_fingerprint": game_before,
        "blocking_action": spec["action"],
        "blocking_intent": spec["intent"],
        "blocking_camera": spec["camera"],
        "blocking_criteria": CRITERIA,
    }
    try:
        outputs, browser = browser_route(source, {**route, "record_motion": True}, scratch, log)
    except StageError as exc:
        if output_path.is_file():
            exc.outputs.insert(0, ("build_web", "Blocking playable.zip", "web_build", output_path))
        raise StageError(str(exc), exc.outputs, details | exc.report) from exc
    outputs.insert(0, ("build_web", "Blocking playable.zip", "web_build", output_path))
    outputs.append(("blocking_route", "Executed blocking route.json", "report", scratch / "route.json"))
    details.update(browser)
    if blocking_inputs(source)[2] != fingerprint or game_fingerprint(game) != game_before:
        raise StageError("The blocking inputs changed during capture. Rerun the playable action.", outputs, details)
    form = {
        "run": scratch.name,
        "action": spec["action"],
        "findings": {name: {"seconds": None, "observation": "", "result": ""} for name in CRITERIA},
        "diagnosis": {"area": "", "fix": ""},
    }
    outputs.append(("blocking_assessment_form", "Blocking assessment template.json", "report",
                    record(scratch, "blocking-assessment-template.json", form)))
    return outputs, details


def verify_blocking(source, details, *, current_game=False):
    from .pipeline import game_fingerprint

    inputs = blocking_inputs(source)
    require(inputs is not None and inputs[2] == details.get("blocking_fingerprint"),
            "The blocking specification or route changed. Rerun and review the playable action.")
    if current_game:
        require(game_fingerprint(source / "game") == details.get("blocking_game_fingerprint"),
                "The playable changed after capture. Rerun the playable action before approval.")


def verify_assessment(source, run, details, decision):
    path = source / ASSESSMENT
    if not path.exists() and decision == "changes":
        return None
    assessment = load_spec(source, ASSESSMENT)
    if assessment.get("run") != run and decision == "changes":
        return None
    require(assessment.get("run") == run and assessment.get("action") == details["blocking_action"],
            "Complete production/blocking-assessment.json for this run and action.")
    diagnosis = assessment.get("diagnosis")
    if decision == "changes" and (not diagnosis or diagnosis == {"area": "", "fix": ""}):
        return None
    findings = assessment.get("findings")
    require(isinstance(findings, dict) and set(findings) == set(CRITERIA),
            "Record a finding for each blocking criterion.")
    duration = details["recording"]["duration_ms"] / 1000
    for name, entry in findings.items():
        require(isinstance(entry, dict), "Provide a timed observation for " + name + ".")
        seconds, observation = entry.get("seconds"), entry.get("observation")
        require(type(seconds) in {int, float} and 0 <= seconds <= duration and math.isfinite(seconds)
                and isinstance(observation, str) and bool(observation.strip()),
                "Provide a clip timestamp and specific observation for " + name + ".")
        require(entry.get("result") in {"pass", "revise"}, "Choose pass or revise for " + name + ".")
    if decision == "approve":
        require(all(entry["result"] == "pass" for entry in findings.values()),
                "Fix the observations marked revise before approving this action.")
    else:
        require(isinstance(diagnosis, dict) and diagnosis.get("area") in FIX_AREAS
                and isinstance(diagnosis.get("fix"), str) and bool(diagnosis["fix"].strip()),
                "For an assessed revision, name the responsible stage and describe the fix.")
    return assessment
