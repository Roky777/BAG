"""Production tool discovery, artifact checks and Godot adapters."""
from functools import lru_cache
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import zipfile

from .runner import StageError, StudioError

RESULT_PREFIX = "TOOLKIT_RESULT "
ARCHIVE_LIMIT = 512 * 1024 * 1024


@lru_cache(maxsize=1)
def capabilities():
    godot = os.getenv("GODOT_BIN") or shutil.which("godot") or shutil.which("godot4")
    if not godot and sys.platform == "darwin":
        candidate = Path("/Applications/Godot.app/Contents/MacOS/Godot")
        if candidate.is_file():
            godot = str(candidate)
    chrome = os.getenv("CHROME_BIN") or shutil.which("chromium") or shutil.which("google-chrome")
    if not chrome and sys.platform == "darwin":
        candidate = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        if candidate.is_file():
            chrome = str(candidate)
    results = {}
    for key, path in (("node", shutil.which("node")), ("chrome", chrome), ("godot", godot),
                      ("ffmpeg", shutil.which("ffmpeg")), ("ffprobe", shutil.which("ffprobe"))):
        version = None
        if path:
            try:
                flag = "-version" if key in ("ffmpeg", "ffprobe") else "--version"
                result = subprocess.run([path, flag], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True, timeout=10, check=True)
                version = result.stdout.splitlines()[0]
            except (OSError, IndexError, subprocess.SubprocessError):
                path = None
        results[key] = {"available": bool(path), "path": path, "version": version}
    import importlib.util
    for name, app in (("blender", "Blender.app/Contents/MacOS/Blender"), ("spine", "Spine.app/Contents/MacOS/Spine"), ("harmony", "Toon Boom Harmony 24 Premium/Harmony Premium.app/Contents/MacOS/Harmony Premium")):
        path = os.getenv(name.upper()+"_BIN") or shutil.which(name)
        candidate = Path("/Applications") / app
        if not path and candidate.is_file():
            path = str(candidate)
        available = bool(path and Path(path).is_file())
        results[name] = {"available":available,"path":path if available else None,"version":None,
                         "message":("Executable detected; export and licensing require verification." if available else "Optional editor unavailable.")}
    if results["blender"]["available"]:
        try:
            output=subprocess.run([results["blender"]["path"],"--version"],capture_output=True,text=True,check=True,timeout=15)
            results["blender"]["version"]=output.stdout.splitlines()[0]
            results["blender"]["message"]="Installed Blender; authoring and export can be tested."
        except (OSError, subprocess.SubprocessError, IndexError):
            results["blender"]["available"]=False
            results["blender"]["message"]="Blender could not be launched."
    rigby_root=Path(os.getenv("RIGBY2D_ROOT",str(Path(__file__).resolve().parents[1]/".tools/rigby2d"))).expanduser()
    rigby=rigby_root/"bin/rigby.js"
    rigby_version=None
    if rigby.is_file() and results["node"]["available"]:
        try:
            result=subprocess.run([results["node"]["path"],str(rigby),"--help"],capture_output=True,text=True,check=True,timeout=15)
            rigby_version=result.stdout.splitlines()[0]
        except (OSError, subprocess.SubprocessError, IndexError):
            pass
    results["rigby2d"]={"available":bool(rigby_version),"path":str(rigby) if rigby_version else None,
                       "version":rigby_version,"message":"Open-source skeletal editor, CLI, MCP and WebGL runtime." if rigby_version else "Install the pinned open-source Rigby2D source."}
    for name, cli, candidates in (
        ("synfig", "synfig", ["/Applications/SynfigStudio.app/Contents/Resources/bin/synfig",
                                 "/Applications/Synfig Studio.app/Contents/Resources/bin/synfig"]),
        ("opentoonz", "tcomposer", ["/Applications/OpenToonz.app/Contents/MacOS/tcomposer",
                                      "/Applications/OpenToonz/OpenToonz.app/Contents/MacOS/tcomposer"])):
        path=os.getenv(name.upper()+"_BIN") or shutil.which(cli) or next((p for p in candidates if Path(p).is_file()), None)
        available=bool(path and Path(path).is_file())
        results[name]={"available":available,"path":path if available else None,"version":None,
                       "message":"Renderer executable detected; validate by rendering an authored scene." if available else "Install the free editor and configure "+name.upper()+"_BIN."}
    results["native_rig"] = {"available":importlib.util.find_spec("PIL") is not None,"path":None,"version":None,"message":"Weighted PNG meshes, browser animation and validation."}
    results["imagegen"] = {"available": None, "path": None, "version": None,
                           "message": "Provided by the AI host. Import original art if the host has no image tool."}
    from .voiceover import voice_capabilities
    results.update(voice_capabilities())
    return results


def executable(name):
    path = capabilities()[name]["path"]
    if not path:
        raise StudioError(f"Install {name}, then restart the runner.")
    return path


def archive_files(source):
    with zipfile.ZipFile(source) as archive:
        infos = archive.infolist()
        if len(infos) > 4000 or sum(info.file_size for info in infos) > ARCHIVE_LIMIT:
            raise StudioError("The archive exceeds the toolkit's size or file-count limit.")
        for info in infos:
            member = PurePosixPath(info.filename)
            if (member.is_absolute() or ".." in member.parts or "\\" in info.filename
                    or info.flag_bits & 1):
                raise StudioError("Archives must use relative paths and contain unencrypted files.")
        if archive.testzip():
            raise StudioError("The archive has a damaged file.")
        return [info.filename for info in infos if not info.is_dir()]


def validate_handoff(source, name, requirements, role):
    if not source.is_file() or not 0 < source.stat().st_size <= 200 * 1024 * 1024:
        raise StudioError("Submit a non-empty file of at most 200 MB.")
    suffix = Path(name).suffix.lower()
    if suffix not in requirements["extensions"]:
        raise StudioError("Expected one of: " + ", ".join(requirements["extensions"]))
    if suffix == ".md":
        if source.stat().st_size > 2_000_000 or len(source.read_text(encoding="utf-8").strip()) < 20:
            raise StudioError("The document needs substantive text and must be below 2 MB.")
    if suffix == ".json":
        if source.stat().st_size > 2_000_000:
            raise StudioError("The metadata file must be below 2 MB.")
        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise StudioError("The metadata is not valid JSON.") from exc
        assets = payload.get("assets") if isinstance(payload, dict) else None
        if not isinstance(assets, list) or not assets or any(
            not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip()
                                                  for key in ("name", "origin", "usage"))
            for item in assets
        ):
            raise StudioError("Provenance needs an assets list with name, origin, and usage for every item.")
    if suffix in (".zip", ".kra", ".ora"):
        try:
            files = archive_files(source)
        except (ValueError, OSError, zipfile.BadZipFile) as exc:
            raise StudioError("The source archive could not be read.") from exc
        if not files:
            raise StudioError("The source archive is empty.")
    if suffix in (".png", ".jpg", ".jpeg", ".webp"):
        with source.open("rb") as stream:
            head = stream.read(24)
        valid = (suffix == ".png" and head.startswith(b"\x89PNG\r\n\x1a\n") and head[12:16] == b"IHDR"
                 or suffix in (".jpg", ".jpeg") and head.startswith(b"\xff\xd8\xff")
                 or suffix == ".webp" and head[:4] == b"RIFF" and head[8:12] == b"WEBP")
        if not valid:
            raise StudioError("The image content does not match its file type.")
        if capabilities()["ffprobe"]["available"]:
            probe = subprocess.run([executable("ffprobe"), "-v", "error", "-select_streams", "v:0",
                                    "-show_entries", "stream=width,height", "-of", "json", str(source)],
                                   capture_output=True, text=True, timeout=20)
            try:
                streams = json.loads(probe.stdout).get("streams", [])
                dimensions = streams[0]["width"], streams[0]["height"]
            except (IndexError, KeyError, ValueError):
                dimensions = 0, 0
            if probe.returncode or min(dimensions) < 32:
                raise StudioError("The image is unreadable or smaller than 32 × 32 pixels.")


def command(args, log, cwd=None, timeout=180, env=None):
    previous_size = log.stat().st_size if log.exists() else 0
    with log.open("a", encoding="utf-8") as transcript:
        transcript.write("$ " + subprocess.list2cmdline([str(value) for value in args]) + "\n")
        transcript.flush()
        try:
            result = subprocess.run(args, cwd=cwd, stdout=transcript, stderr=subprocess.STDOUT,
                                    timeout=timeout, text=True, check=False, env=env)
        except subprocess.TimeoutExpired as exc:
            raise StudioError(f"{Path(args[0]).name} took longer than {timeout} seconds. Check the task log.") from exc
        except OSError as exc:
            raise StudioError(f"Could not start {Path(args[0]).name}: {exc.strerror}") from exc
    with log.open("rb") as transcript:
        transcript.seek(previous_size)
        output = transcript.read().decode(errors="replace")
    if result.returncode:
        raise StudioError(f"{Path(args[0]).name} exited with code {result.returncode}. Open the task log.")
    return output


def godot_import(game, log):
    args = [executable("godot"), "--headless", "--path", str(game)]
    output = command([*args, "--import"], log)
    if re.search(r"(?m)^(SCRIPT ERROR|ERROR):", output):
        raise StudioError("Godot reported a project or script error. Open the task log.")
    return args


def game_manifest(game):
    path = game / "toolkit.json"
    if not path.is_file():
        raise StudioError("Create toolkit.json in the game folder using the toolkit integration guide.")
    try:
        manifest = json.loads(path.read_text())
    except (ValueError, OSError) as exc:
        raise StudioError("toolkit.json must contain valid JSON.") from exc
    if not isinstance(manifest, dict):
        raise StudioError("toolkit.json must be a JSON object.")
    return manifest


def record(scratch, name, data):
    path = scratch / name
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return path


def scenario(game, scratch, log, mode, required):
    args = godot_import(game, log)
    output = command([*args, "--fixed-fps", "60", "--quit-after", "4200", "--", f"--toolkit-{mode}"],
                     log, timeout=150)
    if re.search(r"(?m)^(SCRIPT ERROR|ERROR):", output):
        raise StudioError(f"Godot reported an error during {mode}. Open the task log.")
    for line in reversed(output.splitlines()):
        if line.startswith(RESULT_PREFIX):
            try:
                result = json.loads(line[len(RESULT_PREFIX):])
            except ValueError as exc:
                raise StudioError("The game wrote an invalid scenario result.") from exc
            break
    else:
        raise StudioError("The game exited without a TOOLKIT_RESULT report.")
    cases = result.get("checks") if isinstance(result, dict) else None
    if not isinstance(cases, list) or any(
        not isinstance(case, dict) or not isinstance(case.get("id"), str)
        or not isinstance(case.get("passed"), bool) for case in cases
    ):
        raise StudioError("The game must report named checks with boolean passed values.")
    identifiers = {case["id"] for case in cases}
    if len(identifiers) != len(cases) or not set(required).issubset(identifiers):
        raise StudioError(f"Scenario '{mode}' did not report every required check exactly once.")
    result["mode"] = "simulated in-engine input" if mode == "playtest" else "in-engine geometry checks"
    result["engine"] = capabilities()["godot"]["version"]
    path = record(scratch, "checks.json", result)
    artifacts = [(mode, f"{mode.title()} checks.json", "report", path)]
    details = {"checks": result["checks"], "evidence": result["mode"]}
    if not all(case["passed"] for case in cases):
        with log.open("a") as stream:
            stream.write("\n" + json.dumps(result, indent=2) + "\n")
        raise StageError(f"{mode.title()} checks failed. Read the named failures in the report.", artifacts, details)
    return artifacts, details


def render_game_movie(game, scratch, log, mode, seconds):
    if not isinstance(seconds, int) or not 3 <= seconds <= 45:
        raise StudioError(f"Set the {mode} capture length between 3 and 45 seconds in toolkit.json.")
    source = scratch / f"{mode}.avi"
    target = scratch / f"{mode}.mp4"
    command([executable("godot"), "--path", str(game), "--resolution", "960x540", "--write-movie", str(source),
             "--fixed-fps", "30", "--quit-after", str(30 * seconds), "--", f"--toolkit-{mode}"],
            log, timeout=180)
    if not source.is_file() or source.stat().st_size < 10000:
        raise StudioError("Godot produced no usable movie. Run capture with a desktop graphics session.")
    command([executable("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-i", str(source), "-c:v", "libx264",
             "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
             str(target)], log)
    source.unlink()
    return target


def run_capture(game, scratch, log, manifest):
    godot_import(game, log)
    gameplay = render_game_movie(game, scratch, log, "capture", manifest.get("capture_seconds", 10))
    still = scratch / "gameplay.jpg"
    command([executable("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-ss", "1.1", "-i", str(gameplay),
             "-frames:v", "1", str(still)], log)
    outputs = [("capture", "Gameplay capture.mp4", "video", gameplay),
               ("still", "Gameplay frame.jpg", "image", still)]
    if "character_capture_seconds" in manifest:
        character = render_game_movie(game, scratch, log, "character", manifest["character_capture_seconds"])
        outputs.append(("character_capture", "Character performance review.mp4", "video", character))
    return outputs, {"evidence": "Rendered in Godot using the scripted capture route",
                     "engine": capabilities()["godot"]["version"]}


def audio_report(scratch, log, source):
    output = command([executable("ffprobe"), "-v", "error", "-select_streams", "a:0", "-show_entries",
                      "stream=codec_name,sample_rate,channels:format=duration", "-of", "json", str(source)], log)
    report = json.loads(output[output.index("{"):])
    if not report.get("streams") or float(report.get("format", {}).get("duration", 0)) <= 0:
        raise StudioError("No playable audio track was found.")
    measures = scratch / "loudness.txt"
    loudness = subprocess.run([executable("ffmpeg"), "-hide_banner", "-i", str(source), "-af", "volumedetect",
                               "-f", "null", "-"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                              text=True, timeout=40, check=False)
    if loudness.returncode:
        raise StudioError("The audio decoder reported an error.")
    levels = dict(re.findall(r"(mean_volume|max_volume): ([-\d.]+) dB", loudness.stderr))
    if not levels or float(levels.get("max_volume", "-120")) <= -80:
        raise StudioError("The sound is silent or could not be measured.")
    report["levels_dBFS"] = levels
    measures.write_text(loudness.stderr)
    path = record(scratch, "audio.json", report)
    return [("audio_report", "Audio inspection.json", "report", path)], {"audio": report}


def native_smoke(platform, folder, output, log):
    host = {"darwin": "macOS", "win32": "Windows", "linux": "Linux"}.get(sys.platform)
    if host != platform:
        return None
    if platform == "macOS":
        unpacked = folder / "smoke"
        command(["/usr/bin/ditto", "-x", "-k", str(output), str(unpacked)], log)
        files = [path for path in unpacked.glob("*.app/Contents/MacOS/*") if path.is_file()]
        if len(files) != 1:
            raise StudioError("Could not identify the executable in the macOS app bundle.")
        output = files[0]
    transcript = command([str(output), "--headless", "--quit-after", "24"], log, timeout=20)
    if re.search(r"(?m)^(SCRIPT ERROR|ERROR):", transcript):
        raise StudioError(f"The {platform} package reported a runtime error on launch.")
    return platform


def build_packages(game, scratch, log, manifest):
    args = godot_import(game, log)
    exports = manifest.get("exports")
    if not isinstance(exports, dict) or not exports or set(exports) - {"macOS", "Windows", "Linux", "Web"}:
        raise StudioError("Declare one or more macOS, Windows, Linux, or Web preset names in toolkit.json.")
    outputs, targets, failures, launched = [], [], [], []
    extensions = {"macOS": ".zip", "Windows": ".exe", "Linux": ".x86_64", "Web": ".html"}
    for platform, preset in exports.items():
        if not isinstance(preset, str) or not preset.strip() or len(preset) > 80:
            raise StudioError(f"Give {platform} a valid non-empty Godot export preset name.")
        folder = scratch / platform
        folder.mkdir()
        output = folder / (("index" if platform == "Web" else "Game") + extensions[platform])
        try:
            command([*args, "--export-release", preset, str(output)], log, timeout=250)
            if not output.is_file() or output.stat().st_size < 1000:
                raise StudioError(f"{platform} did not produce a usable game file.")
            if platform == "macOS":
                members = archive_files(output)
                if not any(".app/Contents/MacOS/" in member for member in members):
                    raise StudioError("macOS package has no .app executable.")
                package = output
            else:
                if platform == "Web" and (not (folder / "index.wasm").is_file()
                                          or not (folder / "index.pck").is_file()):
                    raise StudioError("Godot Web export is missing its WASM or game data.")
                package = scratch / f"{platform}.zip"
                with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
                    for file in sorted(folder.iterdir()):
                        if file.is_file():
                            archive.write(file, file.name)
            if platform == "Windows":
                with output.open("rb") as stream:
                    if stream.read(2) != b"MZ":
                        raise StudioError("Windows build does not have a PE executable header.")
            if platform == "Linux":
                with output.open("rb") as stream:
                    if stream.read(4) != b"\x7fELF":
                        raise StudioError("Linux build does not have an ELF executable header.")
            smoke = native_smoke(platform, folder, output, log)
            if smoke:
                launched.append(smoke)
            outputs.append((f"build_{platform.lower()}", f"{platform} build.zip",
                            "web_build" if platform == "Web" else "build", package))
            targets.append(platform)
        except (StudioError, zipfile.BadZipFile) as exc:
            failures.append(f"{platform}: {exc}")
    if failures:
        raise StageError("Export incomplete. " + " ".join(failures), outputs,
                         {"targets": targets, "launched": launched, "errors": failures,
                          "evidence": "Partial package validation"})
    handoff = scratch / "release.md"
    handoff.write_text("# Local release handoff\n\n" +
                       "Packages validated for " + ", ".join(targets) + ".\n\n" +
                       ("Native startup checked on " + ", ".join(launched) + ".\n\n" if launched else "") +
                       "The project playtest is simulated. Before shipping, test clean install, platform input and "
                       "performance, store claims, third-party rights, and the Steam Content Survey.\n")
    outputs.append(("release_notes", "Release handoff.md", "document", handoff))
    return outputs, {"targets": targets, "launched": launched, "engine": capabilities()["godot"]["version"],
                     "evidence": "Release export and package validation"}


def execute_task(definition, root, scratch, submitted):
    game = root / "source" / "game"
    log = scratch / "tool.log"
    imported = [(role, name, "document" if Path(name).suffix == ".md" else
                 "image" if Path(name).suffix.lower() in (".png", ".webp", ".jpg", ".jpeg") else
                 "audio" if role == "cue" else "asset", path) for role, (path, name, _) in submitted.items()]
    kind = definition["kind"]
    if kind == "submit":
        return imported, {"evidence": "Artifact format checked at import. Creative review is separate."}
    if kind == "audio":
        outputs, report = audio_report(scratch, log, submitted["cue"][0])
        if definition["workflow_id"] == "web-production":
            from .production import load_spec
            from .voiceover import verify_voiceover
            source = root / "source"
            plan = load_spec(source, "production/pipeline.json")
            if plan.get("voiceover") is not None:
                try:
                    report["voiceover"] = verify_voiceover(source, plan["voiceover"])
                except StudioError as exc:
                    raise StageError(str(exc), imported + outputs, report) from exc
        return imported + outputs, report
    if kind.startswith("production_"):
        from .pipeline import execute_pipeline
        return execute_pipeline(kind, root, scratch, log)
    if definition["workflow_id"] == "web-production" and definition["id"] == "prototype":
        from .blocking import blocking_inputs, run_blocking
        inputs = blocking_inputs(root / "source")
        if inputs:
            return run_blocking(root / "source", scratch, log, inputs)
    if kind.startswith("web_"):
        from .web import execute_web
        return execute_web(kind, game, scratch, log)
    if not (game / "project.godot").is_file():
        raise StudioError("Add project.godot in the project's source/game directory.")
    if kind == "import":
        path = game / "toolkit.json"
        if path.is_file():
            exports = game_manifest(game).get("exports", {})
            if isinstance(exports, dict) and exports:
                platform = next((key for key in ("Web", "macOS", "Windows", "Linux") if key in exports), None)
                if platform:
                    outputs, report = build_packages(game, scratch, log, {"exports": {platform: exports[platform]}})
                    return [output for output in outputs if output[0] != "release_notes"], report
        godot_import(game, log)
        return [], {"engine": capabilities()["godot"]["version"], "evidence": "Godot project resource import"}
    manifest = game_manifest(game)
    if kind == "poses":
        return scenario(game, scratch, log, "poses", ["weighted_mesh", "reach", "recovery"])
    if kind == "playtest":
        return scenario(game, scratch, log, "playtest", ["launch", "contact", "failure", "retry", "finish", "save"])
    if kind == "capture":
        return run_capture(game, scratch, log, manifest)
    if kind == "export":
        return build_packages(game, scratch, log, manifest)
    raise StudioError(f"Unsupported task adapter '{kind}'.")
