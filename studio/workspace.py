"""Inspect and revise the browser game's working files."""
import hashlib
import json
import os
from pathlib import PurePosixPath
import tempfile
import uuid

from .runner import StudioError
from .web import game_files

TEXT = {".html", ".js", ".mjs", ".css", ".json", ".atlas", ".webmanifest"}
AUDIO = {".wav", ".ogg", ".mp3", ".flac", ".m4a"}
MEDIA = {".png", ".webp", ".jpg", ".jpeg", ".mp4", ".webm"} | AUDIO
NATIVE = {".rigby", ".spine", ".psd", ".kra", ".ora", ".blend", ".skel", ".tnz", ".sif", ".sifz", ".glb"}
MAX_TEXT = 512 * 1024
MAX_MEDIA = 15 * 1024 * 1024


def digest(content):
    return hashlib.sha256(content).hexdigest()


def files(root):
    game = root / "source" / "game"
    if game.resolve() != game or (game / "dist").is_symlink():
        return {}
    try:
        return {relative.as_posix(): path for path, relative in game_files(game)}
    except StudioError:
        return {}


def production_files(root):
    """Expose explicit plan inputs while keeping unrelated source and hidden files private."""
    source = root / "source"
    if source.resolve() != source:
        return {}
    result = {}

    def include(name, section, operation=None):
        if not isinstance(name, str):
            return None
        member = PurePosixPath(name)
        if not member.parts or member.is_absolute() or member.parts[0] == "game" or any(
            part.startswith(".") for part in member.parts
        ):
            return None
        path = source.joinpath(*member.parts)
        if path.resolve() != path or not path.is_file() or not edit_mode(path, "production"):
            return None
        result[member.as_posix()] = (path, section, operation)
        return path

    def read_object(path):
        if not path or path.suffix.lower() != ".json":
            return {}
        try:
            data = json.loads(path.read_bytes())
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    plan = read_object(include("production/pipeline.json", "tools"))
    voiceover = plan.get("voiceover")
    if isinstance(voiceover, dict):
        include(voiceover.get("source"), "audio", "speech_generate")
    design = plan.get("design")
    if isinstance(design, dict) and design.get("kind") == "character" and plan.get("blocking"):
        blocking = read_object(include(plan["blocking"], "scene_blocking"))
        include(blocking.get("route"), "scene_blocking")
        include("production/blocking-assessment.json", "blocking_review")
    recipe = plan.get("character_production")
    if isinstance(recipe, dict) and plan.get("animation_quality") == "production":
        include(recipe.get("art_source"), "art")
        include("production/animation-assessment.json", "animation_review")
    for role, section, dependencies in (
        ("design", "art", ("model_sheet", "pose_sheet")),
        ("animation", "rig", ("source", "rig")),
    ):
        entry = plan.get(role)
        if isinstance(entry, dict):
            path = include(entry.get("source"), section)
            spec = read_object(path)
            source_name = entry.get("source")
            if role == "design" and entry.get("kind") == "character":
                include(source_name, section, "character_review")
                actions = spec.get("actions")
                for action in actions if isinstance(actions, list) else ():
                    phases = action.get("phases") if isinstance(action, dict) else None
                    for phase in phases if isinstance(phases, list) else ():
                        if isinstance(phase, dict):
                            include(phase.get("target_image"), section)
            if role == "animation":
                operation = {"rigby": "rigby_author", "native_rig": "render_rig",
                             "blender": "blender_export" if spec.get("source") else "blender_author",
                             "spine": "spine_export"}
                method = entry.get("method")
                if isinstance(method, str):
                    include(source_name, section, operation.get(method))
            for key in dependencies:
                include(spec.get(key), section)
            if role == "design" and isinstance(spec.get("registration"), dict):
                registration = spec["registration"]
                include(registration.get("master"), section)
                layers = registration.get("layers", [])
                for layer in layers if isinstance(layers, list) else ():
                    if isinstance(layer, dict):
                        include(layer.get("image"), section)
            if role == "animation" and isinstance(spec.get("review"), dict):
                targets = spec["review"].get("pose_targets", [])
                for target in targets if isinstance(targets, list) else ():
                    if isinstance(target, dict):
                        include(target.get("image"), section)
    for kind, section in (("cinematics", "cinematics"), ("routes", "quality")):
        entries = plan.get(kind)
        for entry in entries if isinstance(entries, list) else ():
            if isinstance(entry, dict):
                editor = entry.get("editor")
                operation = "browser_route" if kind == "routes" else (
                    editor + "_render" if editor in ("opentoonz", "synfig") else None)
                spec = read_object(include(entry.get("source"), section, operation))
                if kind == "cinematics":
                    include(spec.get("source"), section)
                    include(spec.get("audio"), section)
                    resources = spec.get("resources", [])
                    for name in resources if isinstance(resources, list) else ():
                        include(name, section)
    return result


def available(root):
    game = [{"path": name, "mode": mode, "scope": "game"} for name, path in sorted(files(root).items())
            if (mode := edit_mode(path))]
    production = [{"path": name, "mode": edit_mode(path, "production"), "scope": "production", "section": section,
                   "operation": operation}
                  for name, (path, section, operation) in sorted(production_files(root).items())]
    return game + production


def edit_mode(path, scope="game"):
    suffix = path.suffix.lower()
    if suffix in TEXT and path.stat().st_size <= MAX_TEXT:
        return "text"
    if suffix in MEDIA and path.stat().st_size <= MAX_MEDIA:
        return "media"
    if scope == "production" and suffix in NATIVE and path.stat().st_size <= MAX_MEDIA:
        return "native"
    return None


def editable_file(root, name, scope="game"):
    if not isinstance(name, str):
        raise StudioError("Choose a working file.")
    if scope == "production":
        path, _, _ = production_files(root).get(name, (None, None, None))
    else:
        if scope != "game":
            raise StudioError("Choose the game or production files.")
        path = files(root).get(name)
    if path is None or not edit_mode(path, scope):
        raise StudioError("This file is unavailable for dashboard editing.")
    return path


def file_payload(root, name, scope="game"):
    path = editable_file(root, name, scope)
    content = path.read_bytes()
    mode = edit_mode(path, scope)
    version = revision_dir(root, path)
    try:
        text = content.decode("utf-8") if mode == "text" else None
    except UnicodeDecodeError as exc:
        raise StudioError("The working text file must use UTF-8 encoding.") from exc
    return {"path": name, "mode": mode, "scope": scope, "digest": digest(content), "text": text,
            "can_undo": (version / "previous").is_file() and (version / "current").is_file()
            and (version / "current").read_text() == digest(content)}


def revision_dir(root, path):
    return root / "manual-edits" / digest(path.relative_to(root).as_posix().encode())


def replace_file(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as pending:
        pending.write(content)
    try:
        os.chmod(pending.name, path.stat().st_mode & 0o777)
        os.replace(pending.name, path)
    finally:
        if os.path.exists(pending.name):
            os.unlink(pending.name)


def validate(path, content, scope="game", replacement_name=None):
    mode = edit_mode(path, scope)
    if mode == "text":
        if len(content) > MAX_TEXT:
            raise StudioError("Keep the edited text file below 512 KB.")
        text = content.decode("utf-8")
        if path.suffix.lower() in {".json", ".webmanifest"}:
            json.loads(text, parse_constant=invalid_json_value)
        return
    if not content or len(content) > MAX_MEDIA:
        raise StudioError("Choose a media file under 15 MB.")
    suffix = path.suffix.lower()
    if mode == "native":
        if not isinstance(replacement_name, str) or PurePosixPath(replacement_name).suffix.lower() != suffix:
            raise StudioError("Choose a replacement from the same authoring tool and file format.")
        return
    if suffix in {".png", ".webp", ".jpg", ".jpeg"}:
        from io import BytesIO
        from PIL import Image
        with Image.open(BytesIO(content)) as image:
            expected = {".png": "PNG", ".webp": "WEBP", ".jpg": "JPEG", ".jpeg": "JPEG"}[suffix]
            if image.format != expected:
                raise StudioError("Use the same image format as the original.")
            image.verify()
        return
    signatures = {".wav": content[:4] == b"RIFF" and content[8:12] == b"WAVE",
                  ".ogg": content.startswith(b"OggS"),
                  ".mp3": content.startswith(b"ID3") or (len(content) > 1 and content[0] == 255 and content[1] & 224 == 224),
                  ".flac": content.startswith(b"fLaC"), ".m4a": content[4:8] == b"ftyp",
                  ".mp4": content[4:8] == b"ftyp", ".webm": content.startswith(b"\x1a\x45\xdf\xa3")}
    if not signatures.get(suffix):
        raise StudioError("Use the same audio format as the original.")


def invalid_json_value(value):
    raise StudioError(f"Invalid JSON value {value}.")


def revise(studio, project, name, expected, content=None, *, scope="game", replacement_name=None):
    """Write a revision or undo the last dashboard edit if the file still matches."""
    root = studio.project_path(project)
    with studio.connection(write=True) as db:
        studio._recover(db, project)
        if studio.has_active_run(db, project):
            raise StudioError("Wait for the active tool job before editing the working file.")
        path = editable_file(root, name, scope)
        section = production_files(root)[name][1] if scope == "production" else None
        old = path.read_bytes()
        if digest(old) != expected:
            raise StudioError("The file changed on disk. Reopen it before applying your edit.")
        version = revision_dir(root, path)
        previous, current = version / "previous", version / "current"
        undo = content is None
        if undo:
            if not previous.is_file() or not current.is_file() or current.read_text() != expected:
                raise StudioError("There is no matching dashboard edit to undo.")
            content = previous.read_bytes()
        else:
            validate(path, content, scope, replacement_name)
        if content == old:
            return file_payload(root, name, scope)
        version.mkdir(parents=True, exist_ok=True)
        # Retain the original bytes off the game tree, even after subsequent edits.
        (version / f"{uuid.uuid4().hex}-{path.name}").write_bytes(old)
        if path.read_bytes() != old:
            raise StudioError("The file changed on disk. Reopen it before applying your edit.")
        replace_file(path, content)
        if undo:
            previous.unlink()
            current.unlink()
        else:
            previous.write_bytes(old)
            current.write_text(digest(content))
        states = studio._rows(db, project)
        tasks = {"tools": ("character_design", "rig", "capture", "playtest"),
                 "art": ("character_design", "art"), "rig": ("rig",),
                 "cinematics": ("capture",), "quality": ("playtest",), "audio": ("audio",),
                 "animation_review": ("playtest",), "scene_blocking": ("prototype",),
                 "blocking_review": ()}
        if section == "quality":
            plan = json.loads((root / "source/production/pipeline.json").read_text())
            if isinstance(plan.get("motion_review"), dict) and plan["motion_review"].get("cases"):
                tasks["quality"] = ("capture",)
        affected = tasks.get(section, ("rig", "audio") if path.suffix.lower() in AUDIO else ("rig",))
        for task in affected:
            if task in states:
                studio._invalidate(db, project, task, include=True)
        studio._event(db, project, None, None, "manual_edit",
                      f"{'Restored' if undo else 'Edited'} working file {name}. Rerun the affected checks.")
    return file_payload(root, name, scope)
