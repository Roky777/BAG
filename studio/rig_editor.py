"""Apply a manual pose or animation edit through the same Rigby2D authoring pipeline."""
import json
from pathlib import Path, PurePosixPath
import tempfile

from .animation_editors import export_rigby
from .production import load_spec, local_file, number, require
from .runner import StudioError, now, read_digest
from .workspace import digest, files, replace_file


def project_rig(root):
    source = root / "source"
    plan = load_spec(source, "production/pipeline.json")
    motion = plan.get("animation", {})
    require(isinstance(motion, dict) and motion.get("method") == "rigby",
            "The visual editor is available for projects with a Rigby2D character.")
    specification = local_file(source, motion.get("source"), {".json"})
    target = motion.get("integration")
    require(isinstance(target, str) and bool(target.strip()), "Set the rig integration directory in the production plan.")
    directory = PurePosixPath(target)
    require(not directory.is_absolute() and ".." not in directory.parts and "\\" not in target,
            "Use a relative rig integration directory.")
    working = files(root)
    rig = working.get((directory / "character.json").as_posix())
    atlas = working.get((directory / "character.atlas").as_posix())
    require(rig and atlas, "Build and integrate the Rigby2D character before opening its editor.")
    return specification, rig, atlas.parent


def rig_asset(root, name):
    _, _, directory = project_rig(root)
    member = PurePosixPath(name)
    require(not member.is_absolute() and ".." not in member.parts, "Rig asset not found.")
    if name not in ("character.json", "character.atlas"):
        require(member.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}, "Rig asset not found.")
    path = directory.joinpath(*member.parts)
    require(path.resolve() == path and path.is_file(), "Rig asset not found.")
    return path


def revision(specification, rig):
    return digest((read_digest(specification) + read_digest(rig)).encode())


def metadata(root):
    specification, rig, _ = project_rig(root)
    return {"revision": revision(specification, rig)}


def operations(change, exported):
    bone = change.get("bone")
    require(isinstance(bone, str) and any(entry["name"] == bone for entry in exported["bones"]),
            "Choose a bone from the exported rig.")
    values = {field: change.get(field) for field in ("x", "y", "rotation")}
    require(all(number(value) for value in values.values()), "Supply finite X, Y and rotation values.")
    animation = change.get("animation")
    if animation is None:
        return [{"op": "set_bone_setup", "bone": bone, **values}]
    time = change.get("time")
    require(isinstance(animation, str) and animation in exported["animations"] and number(time) and 0 <= time <= 600,
            "Choose an exported animation and a valid key time.")
    channels = change.get("channels", ["translate", "rotate"])
    require(isinstance(channels, list) and 1 <= len(channels) <= 2
            and all(value in ("translate", "rotate") for value in channels)
            and len(set(channels)) == len(channels), "Choose the animation channels to edit.")
    curve = change.get("curve", "linear")
    require(curve in ("linear", "easeIn", "easeOut", "easeInOut", "stepped"), "Choose a supported key easing.")
    shared = {"op": "set_bone_key", "bone": bone, "animation": animation, "time": time, "curve": curve}
    params = {"translate": {"x": values["x"], "y": values["y"]}, "rotate": {"value": values["rotation"]}}
    return [{**shared, "channel": channel, **params[channel]} for channel in channels]


def ensure_idle(studio, db, project):
    studio._recover(db, project)
    if any(row["status"] == "running" for row in studio._rows(db, project).values()):
        raise StudioError("Wait for the active production task before saving a rig edit.")


def edit(studio, project, change):
    root = studio.project_path(project)
    specification, rig, integration = project_rig(root)
    expected = change.get("revision")
    with studio.connection(write=True) as db:
        ensure_idle(studio, db, project)
        require(revision(specification, rig) == expected, "The rig changed on disk. Reload the editor before saving.")
        old_spec = specification.read_bytes()
        old_rig = rig.read_bytes()
    spec = json.loads(old_spec)
    edits = spec.setdefault("edits", [])
    require(isinstance(edits, list), "The rig authoring specification needs an edits array.")
    edits.extend(operations(change, json.loads(old_rig)))
    new_spec = (json.dumps(spec, indent=2, ensure_ascii=False) + "\n").encode()
    with tempfile.TemporaryDirectory(prefix="bag-rig-edit-", dir=studio.home) as temporary:
        stage = Path(temporary)
        _, site, _, _, _ = export_rigby(root / "source", spec, stage, stage / "edit.log")
        for path in site.iterdir():
            if path.name != "character.json" and path.is_file():
                original = integration / path.name
                require(original.resolve() == original and original.is_file() and read_digest(original) == read_digest(path),
                        "The authoring assets and the working atlas differ. Reintegrate the rig before editing.")
        new_rig = (site / "character.json").read_bytes()

        with studio.connection(write=True) as db:
            ensure_idle(studio, db, project)
            require(project_rig(root) == (specification, rig, integration) and revision(specification, rig) == expected,
                    "The rig changed on disk. Reload the editor before saving.")
            history = root / "manual-edits" / "rig"
            history.mkdir(parents=True, exist_ok=True)
            backup = history / f"{expected}.json"
            backup.write_text(json.dumps({"specification": old_spec.decode(), "rig": old_rig.decode(),
                                          "date": now()}, ensure_ascii=False))
            try:
                replace_file(specification, new_spec)
                replace_file(rig, new_rig)
            except OSError:
                if specification.read_bytes() == new_spec:
                    replace_file(specification, old_spec)
                raise
            studio._invalidate(db, project, "rig", include=True)
            label = change.get("animation") or "rest pose"
            studio._event(db, project, None, None, "manual_edit",
                          f"Adjusted {change['bone']} in {label}. Rerun the rig and gameplay checks.")
    return metadata(root)
