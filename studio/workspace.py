"""Inspect and revise the browser game's working files."""
import hashlib
import json
import os
import tempfile
import uuid

from .runner import StudioError
from .web import game_files

TEXT = {".html", ".js", ".mjs", ".css", ".json", ".atlas", ".webmanifest"}
MEDIA = {".png", ".webp", ".jpg", ".jpeg", ".wav", ".ogg", ".mp3"}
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


def available(root):
    return [{"path": name, "mode": mode} for name, path in sorted(files(root).items())
            if (mode := edit_mode(path))]


def edit_mode(path):
    suffix = path.suffix.lower()
    if suffix in TEXT and path.stat().st_size <= MAX_TEXT:
        return "text"
    if suffix in MEDIA and path.stat().st_size <= MAX_MEDIA:
        return "media"
    return None


def editable_file(root, name):
    if not isinstance(name, str):
        raise StudioError("Choose a working file.")
    path = files(root).get(name)
    if path is None or not edit_mode(path):
        raise StudioError("This file is unavailable for dashboard editing.")
    return path


def file_payload(root, name):
    path = editable_file(root, name)
    content = path.read_bytes()
    mode = edit_mode(path)
    version = revision_dir(root, path)
    try:
        text = content.decode("utf-8") if mode == "text" else None
    except UnicodeDecodeError as exc:
        raise StudioError("The working text file must use UTF-8 encoding.") from exc
    return {"path": name, "mode": mode, "digest": digest(content), "text": text,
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


def validate(path, content):
    mode = edit_mode(path)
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
                  ".mp3": content.startswith(b"ID3") or (len(content) > 1 and content[0] == 255 and content[1] & 224 == 224)}
    if not signatures.get(suffix):
        raise StudioError("Use the same audio format as the original.")


def invalid_json_value(value):
    raise StudioError(f"Invalid JSON value {value}.")


def revise(studio, project, name, expected, content=None):
    """Write a revision or undo the last dashboard edit if the file still matches."""
    root = studio.project_path(project)
    with studio.connection(write=True) as db:
        studio._recover(db, project)
        if any(row["status"] == "running" for row in studio._rows(db, project).values()):
            raise StudioError("Wait for the active tool job before editing the working file.")
        path = editable_file(root, name)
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
            validate(path, content)
        if content == old:
            return file_payload(root, name)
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
        if "rig" in states:
            studio._invalidate(db, project, "rig", include=True)
        studio._event(db, project, None, None, "manual_edit",
                      f"{'Restored' if undo else 'Edited'} working file {name}. Rerun the affected checks.")
    return file_payload(root, name)
