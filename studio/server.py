"""Loopback control center and isolated browser game preview."""
import base64
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path, PurePosixPath
import re
import secrets
import tempfile
from threading import Thread
import time
from urllib.parse import parse_qs, unquote, urlsplit
import zipfile

from .runner import ROOT, StudioError

DASHBOARD = ROOT / "dashboard"
ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")


class HttpHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def payload(self, body, content_type, status=200, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def json(self, value, status=200):
        self.payload(json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

    def local_host(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                            f"localhost:{self.server.server_port}")

    def do_GET(self):
        try:
            if not self.local_host():
                self.json({"error": "Use the printed localhost address."}, 403)
                return
            self.get(urlsplit(self.path))
        except StudioError as exc:
            self.json({"error": str(exc)}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def get(self, url):
        raise NotImplementedError


class Preview(HttpHandler):
    """Serve browser builds and working files from an origin with no dashboard API."""
    def get(self, url):
        parts = unquote(url.path).strip("/").split("/", 1)
        if parts[0] == "work" and len(parts) == 2:
            from .workspace import files
            project, _, member = parts[1].partition("/")
            root = self.server.studio.project_path(project)
            path = files(root).get(member)
            if path is None or not path.is_relative_to(root):
                raise StudioError("Working preview file not found.")
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            return self.payload(path.read_bytes(), mime, headers={"Cache-Control": "no-store"})
        if len(parts) != 2 or not ID_PATTERN.fullmatch(parts[0]):
            raise StudioError("Preview not found.")
        artifact, path = self.server.studio.artifact(parts[0])
        member = PurePosixPath(parts[1])
        if artifact["kind"] != "web_build" or member.is_absolute() or ".." in member.parts:
            raise StudioError("Preview not found.")
        suffix = member.suffix.lower()
        if suffix not in {".html", ".js", ".mjs", ".wasm", ".pck", ".png", ".webp", ".jpg", ".jpeg", ".svg", ".avif", ".ico", ".css", ".json", ".wav", ".mp3", ".ogg", ".woff", ".woff2", ".ttf", ".webmanifest", ".mp4", ".webm", ".atlas", ".ktx2", ".bin", ".dat", ".skel", ".gz"}:
            raise StudioError("Preview file not found.")
        with zipfile.ZipFile(path) as archive:
            try:
                body = archive.read(member.as_posix())
            except KeyError as exc:
                raise StudioError("Preview file not found.") from exc
        mime = mimetypes.guess_type(member.name)[0] or "application/octet-stream"
        self.payload(body, mime, headers={"Cross-Origin-Opener-Policy": "same-origin",
                                          "Cross-Origin-Embedder-Policy": "require-corp"})


class ControlCenter(HttpHandler):
    def get(self, url):
        path = url.path
        args = parse_qs(url.query)
        query = lambda key, default="": args.get(key, [default])[0]
        studio = self.server.studio
        if path == "/api/hello":
            return self.json({"token": self.server.token, "preview": self.server.preview, "projects": studio.projects()})
        if path == "/api/project":
            return self.json(studio.snapshot(query("project")))
        if path == "/api/workspace":
            from .workspace import available, editable_file, file_payload, files
            root = studio.project_path(query("project"))
            if query("file"):
                scope = query("scope", "game")
                if query("download") == "1":
                    file = editable_file(root, query("file"), scope)
                    name = re.sub(r"[^a-zA-Z0-9_. -]", "_", file.name)
                    return self.payload(file.read_bytes(), "application/octet-stream",
                                        headers={"Content-Disposition": f'attachment; filename="{name}"'})
                return self.json(file_payload(root, query("file"), scope))
            from .rig_editor import metadata
            try:
                can_edit_rig = bool(metadata(root))
            except (StudioError, OSError, ValueError):
                can_edit_rig = False
            return self.json({"files": available(root), "playable": "index.html" in files(root), "rigEditor": can_edit_rig})
        if path == "/api/rig":
            from .rig_editor import metadata
            return self.json(metadata(studio.project_path(query("project"))))
        if path.startswith("/rig-assets/"):
            from .rig_editor import rig_asset
            project, _, name = unquote(path).removeprefix("/rig-assets/").partition("/")
            asset = rig_asset(studio.project_path(project), name)
            return self.payload(asset.read_bytes(), mimetypes.guess_type(asset.name)[0] or "text/plain")
        if path.startswith("/rig-editor/vendor/"):
            from .animation_editors import rigby_location
            name = PurePosixPath(unquote(path).removeprefix("/rig-editor/vendor/"))
            source = rigby_location() / "src"
            asset = (source / name).resolve()
            if (name.suffix != ".js" or not name.parts or name.parts[0] not in {"core", "webgl"}
                    or not asset.is_relative_to(source) or not asset.is_file()):
                raise StudioError("Rig editor module not found.")
            return self.payload(asset.read_bytes(), "text/javascript")
        if path == "/rig-editor/runtime.mjs":
            return self.payload((ROOT / "adapters/rigby/runtime.mjs").read_bytes(), "text/javascript")
        if path == "/api/events":
            return self.events(query("project"), query("after", "0"))
        if path == "/api/log":
            return self.live_log(query("project"), query("run"))
        if path.startswith("/artifact/"):
            return self.artifact(path.removeprefix("/artifact/"), query("download") == "1")
        files = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css", "/theme.css": "theme.css",
                 "/rig-editor/": "rig-editor.html", "/rig-editor/edit.mjs": "rig-editor.mjs",
                 "/rig-editor/edit.css": "rig-editor.css"}
        if path in files:
            file = DASHBOARD / files[path]
            return self.payload(file.read_bytes(), mimetypes.guess_type(file.name)[0] or "text/plain",
                                headers={"Content-Security-Policy": "default-src 'self'; img-src 'self' data:; "
                                         f"style-src 'self'; frame-src {self.server.preview}; "
                                         "object-src 'none'; frame-ancestors 'none'"})
        self.json({"error": "Page not found."}, 404)

    def events(self, project, after):
        studio = self.server.studio
        try:
            last = max(0, int(self.headers.get("Last-Event-ID") or after))
        except ValueError:
            last = 0
        rows = studio.events_since(project, last)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(b"retry: 500\n\n")
        deadline = time.monotonic() + 50
        while time.monotonic() < deadline:
            if rows:
                last = rows[-1]["seq"]
                self.wfile.write(f"id: {last}\ndata: {json.dumps(rows, ensure_ascii=False)}\n\n".encode())
            else:
                self.wfile.write(b": idle\n\n")
            self.wfile.flush()
            time.sleep(1)
            rows = studio.events_since(project, last)

    def live_log(self, project, run):
        if not ID_PATTERN.fullmatch(run):
            raise StudioError("Run not found.")
        root = self.server.studio.project_path(project)
        path = root / "runs" / run / "tool.log"
        if not path.is_file():
            return self.json({"log": ""})
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - 70000))
            self.json({"log": stream.read().decode(errors="replace")})

    def artifact(self, artifact_id, download):
        info, path = self.server.studio.artifact(artifact_id)
        suffix = path.suffix.lower()
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if suffix not in {".png", ".webp", ".jpg", ".jpeg", ".mp4", ".mp3", ".wav", ".ogg", ".json", ".md", ".txt"}:
            download = True
            mime = "application/octet-stream"
        if suffix in {".md", ".txt"}:
            mime = "text/plain; charset=utf-8"
        length = path.stat().st_size
        start, end = 0, length - 1
        range_value = self.headers.get("Range")
        if range_value:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_value)
            if match:
                lower, upper = match.groups()
                start = int(lower) if lower else max(0, length - int(upper or 0))
                end = min(end, int(upper)) if lower and upper else end
            if not match or not 0 <= start <= end:
                self.payload(b"", "application/octet-stream", 416, {"Content-Range": f"bytes */{length}"})
                return
        self.send_response(206 if range_value else 200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("X-Content-Type-Options", "nosniff")
        if range_value:
            self.send_header("Content-Range", f"bytes {start}-{end}/{length}")
        if download:
            name = re.sub(r"[^a-zA-Z0-9_. -]", "_", info["name"])
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        with path.open("rb") as stream:
            stream.seek(start)
            remaining = end - start + 1
            while remaining:
                chunk = stream.read(min(65536, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def do_POST(self):
        try:
            if (not self.local_host() or not secrets.compare_digest(self.headers.get("X-Studio-Token", ""),
                                                                    self.server.token)):
                self.json({"error": "Refresh the local control center."}, 403)
                return
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 22 * 1024 * 1024 or self.headers.get_content_type() != "application/json":
                self.json({"error": "Send a JSON request of at most 22 MB."}, 413)
                return
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise StudioError("Send a JSON object.")
            result, status = self.mutation(urlsplit(self.path).path, body)
            self.json(result, status)
        except (StudioError, ValueError, KeyError, TypeError, OSError) as exc:
            self.json({"error": str(exc)}, 400)

    def mutation(self, path, body):
        studio = self.server.studio
        if path == "/api/start":
            return studio.start_project(body["project"], body["title"], body["gdd"]), 201
        if path == "/api/run":
            project, task = body["project"], body["task"]
            begun = studio._begin(project, task, bool(body.get("retry")))
            if begun.get("reused"):
                return begun, 200
            future = self.server.workers.submit(studio.run_task, project, task, begun=begun)
            future.add_done_callback(self.report_background_error)
            return {"run": begun["run"], "status": "running"}, 202
        if path == "/api/produce":
            from .production import produce
            return produce(studio, body["project"], body["operation"], body["specification"]), 200
        if path == "/api/review":
            return studio.record_review(**body), 200
        if path == "/api/pause":
            return studio.set_pause(body["project"], body["paused"]), 200
        if path == "/api/workspace":
            from .workspace import revise
            values = [body["project"], body["file"], body["digest"]]
            scope = body.get("scope", "game")
            if body.get("undo") is True:
                return revise(studio, *values, scope=scope), 200
            content = (body["text"].encode("utf-8") if "text" in body else
                       base64.b64decode(body["content"], validate=True))
            return revise(studio, *values, content, scope=scope, replacement_name=body.get("replacementName")), 200
        if path == "/api/rig":
            from .rig_editor import edit
            return edit(studio, body["project"], body), 200
        if path == "/api/upload":
            filename = Path(body["name"]).name
            content = base64.b64decode(body["content"], validate=True)
            with tempfile.TemporaryDirectory(dir=studio.home, prefix="upload-") as directory:
                file = Path(directory) / filename
                file.write_bytes(content)
                return studio.submit_artifact(body["project"], body["task"], body["role"], file), 201
        return {"error": "Route not found."}, 404

    @staticmethod
    def report_background_error(future):
        if future.exception():
            import traceback
            traceback.print_exception(future.exception())


def serve(studio, port):
    with ThreadingHTTPServer(("127.0.0.1", port), ControlCenter) as main:
        with ThreadingHTTPServer(("127.0.0.1", 0), Preview) as preview, ThreadPoolExecutor(max_workers=2) as workers:
            main.studio = preview.studio = studio
            main.workers = workers
            main.token = secrets.token_urlsafe(32)
            main.preview = f"http://127.0.0.1:{preview.server_port}"
            worker = Thread(target=preview.serve_forever, daemon=True)
            worker.start()
            print(f"Local control center http://127.0.0.1:{main.server_port}", flush=True)
            try:
                main.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                preview.shutdown()
