"""Build, launch, capture, and test local JavaScript games in Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
from threading import Thread
import zipfile

from .runner import ROOT, StageError, StudioError
from .tools import command, executable, record


class StaticPreview(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def staging_server(directory):
    handler = partial(StaticPreview, directory=str(directory))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def game_files(game):
    source = game / "dist" if (game / "dist" / "index.html").is_file() else game
    if not (source / "index.html").is_file():
        raise StudioError("Add a browser entry at source/game/index.html or source/game/dist/index.html.")
    for current, directories, files in os.walk(source):
        directories[:] = sorted(name for name in directories if not name.startswith(".")
                                and name not in {"node_modules", "tests"} and
                                not (Path(current) / name).is_symlink())
        for name in sorted(files):
            file = Path(current) / name
            if name.startswith(".") or file.is_symlink() or name == "toolkit.json":
                continue
            if file.name.startswith(("LICENSE","NOTICE","THIRD_PARTY_NOTICES")) or file.suffix.lower() in {".html",".js",".mjs",".css",".json",".png",".webp",".jpg",".jpeg",
                    ".svg",".avif",".ico",".wav",".mp3",".ogg",".woff",".woff2",".ttf",".wasm",".map",".webmanifest",".mp4",".webm",".atlas",".ktx2",".bin",".dat",".skel",".gz"}:
                yield file, file.relative_to(source)


def package_game(game, scratch):
    bundle = scratch / "site"
    bundle.mkdir()
    size = 0
    with zipfile.ZipFile(scratch / "Browser game.zip", "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as package:
        for file, relative in game_files(game):
            dest = bundle / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, dest)
            size += dest.stat().st_size
            package.write(dest, relative.as_posix())
    return bundle, scratch / "Browser game.zip", size


def chrome_report(url, route, scratch, log, seconds=0):
    output = command([executable("node"), str(ROOT / "adapters" / "browser.mjs"), executable("chrome"),
                      url, route, str(scratch), str(seconds)], log, timeout=190)
    for line in reversed(output.splitlines()):
        if line.startswith("WEB_REPORT "):
            return json.loads(line.removeprefix("WEB_REPORT "))
    raise StudioError("The browser exited without recording evidence.")


def movie_frames(scratch, route, log):
    frames = scratch / f"{route}-frames"
    path = scratch / f"{route}.mp4"
    command([executable("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-framerate", "30",
             "-i", str(frames / "%04d.jpg"), "-pix_fmt", "yuv420p", "-c:v", "libx264",
             "-crf", "19", "-movflags", "+faststart", str(path)], log)
    shutil.rmtree(frames)
    return path


def motion_sheet(scratch, route, path, log, seconds):
    """Sample the rendered video at fixed half-second intervals for visual review."""
    target = scratch / f"{route}-contact-sheet.jpg"
    command([executable("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error",
             "-i", str(path), "-vf",
             f"fps=2,scale=320:180,tile=4x{(seconds * 2 + 3) // 4}:padding=4:margin=4:color=0x141722",
             "-frames:v", "1", str(target)], log)
    if not target.is_file() or target.stat().st_size < 1000:
        raise StudioError("The animation contact sheet could not be rendered.")
    return target


def execute_web(kind, game, scratch, log, pose_checks=None):
    bundle, package, size = package_game(game, scratch)
    manifest = game / "toolkit.json"
    config = json.loads(manifest.read_text()) if manifest.is_file() else {}
    with staging_server(bundle) as url:
        if kind in ("web_preview", "web_release"):
            report = chrome_report(url, "preview", scratch, log)
            report["package_bytes_uncompressed"] = size
            outputs = [("build_web", "Browser game.zip", "web_build", package),
                       ("opening", "Opening frame.png", "image", scratch / "opening.png"),
                       ("mobile", "Narrow viewport.png", "image", scratch / "mobile.png")]
            path = record(scratch, "browser.json", report)
            outputs.append(("browser_report", "Browser inspection.json", "report", path))
            if not report.get("mobileFits"):
                raise StageError("The page overflowed the narrow test viewport.", outputs, report)
            return outputs, {"evidence":"Chrome launched the packaged web game", **report}
        if kind in ("web_poses", "web_playtest"):
            mode = kind.removeprefix("web_")
            report = chrome_report(url, mode, scratch, log)
            required = set(pose_checks or ["weighted_mesh","reach","recovery"]) if mode == "poses" else {
                "launch","contact","failure","retry","finish","save"}
            actual = report.get("checks", [])
            if (not isinstance(actual, list) or any(not isinstance(item, dict) or
                not isinstance(item.get("id"), str) or not isinstance(item.get("passed"), bool) for item in actual)
                or not required.issubset({item["id"] for item in actual})):
                raise StudioError("Browser checks did not return every named result required for this task.")
            path = record(scratch, "checks.json", report)
            outputs = [(mode, f"{mode.title()} checks.json", "report", path),
                       (mode + "_frame", f"{mode.title()} evidence.png", "image", scratch / f"{mode}.png")]
            details = {"checks":actual, "evidence":"Automated JavaScript gameplay or pose checks run inside Chrome"}
            if any(not item["passed"] for item in actual):
                raise StageError("The browser checks reported a failed result.", outputs, details)
            return outputs, details
        if kind == "web_capture":
            outputs = []
            for mode, label in (("capture", "Browser gameplay review"), ("character", "Character animation review")):
                seconds = config.get("capture_seconds", 9) if mode == "capture" else config.get("character_capture_seconds", 7)
                chrome_report(url, mode, scratch, log, seconds)
                path = movie_frames(scratch, mode, log)
                outputs.append(("capture" if mode == "capture" else "character_capture", label + ".mp4", "video", path))
                sheet = motion_sheet(scratch, mode, path, log, seconds)
                outputs.append((mode + "_contact_sheet", label + " — contact sheet.jpg", "image", sheet))
            return outputs, {"evidence":"Browser capture at 30 fps with half-second contact sheets. Clips show rendered visuals; review audio in the playable build."}
    raise StudioError("Unsupported browser production task.")
