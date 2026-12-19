"""Project state, task lifecycle, artifacts and reviews."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import uuid

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOME = ROOT / ".studio"
DEFAULT_WORKFLOW = "web-production"
WORKFLOWS = {key: json.loads((ROOT / "workflows" / f"{key}.json").read_text())
             for key in ("web-production", "web-2d", "godot-2d")}


def task_definitions(workflow):
    config = WORKFLOWS[workflow]
    return {task["id"]: {**task, "workflow_version": config["version"], "workflow_id": workflow}
            for task in config["tasks"]}
STATES_GOOD = ("validated", "approved")
SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,55}$")


class StudioError(Exception):
    pass


class StageError(StudioError):
    def __init__(self, message, outputs, report):
        super().__init__(message)
        self.outputs = outputs
        self.report = report


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def read_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stage_signature(definition, root, inputs, deps):
    from .tools import capabilities
    parts = [str(definition["workflow_version"]), definition["workflow_id"], definition["id"]]
    parts.extend(f"{role}:{data[2]}" for role, data in sorted(inputs.items()))
    parts.extend(f"{dep}:{run}" for dep, run in sorted(deps.items()))
    if definition["kind"] != "submit":
        parts.extend(str(tool["version"]) for tool in capabilities().values() if tool["available"])
    if definition["kind"] not in ("submit", "audio") and root.exists():
        for directory, children, files in os.walk(root):
            children[:] = sorted(name for name in children if not name.startswith("."))
            for filename in sorted(files):
                path = Path(directory) / filename
                if not filename.startswith(".") and path.suffix not in (".uid", ".import", ".tmp") and not path.is_symlink():
                    parts.append(f"{path.relative_to(root).as_posix()}:{read_digest(path)}")
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def owner_exists(pid):
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except ProcessLookupError:
        return False


def json_rows(cursor):
    return [dict(row) for row in cursor]


class Studio:
    def __init__(self, home=None):
        self.home = Path(home or os.getenv("GAME_TOOLKIT_HOME", DEFAULT_HOME)).expanduser().resolve()
        self.home.mkdir(parents=True, exist_ok=True)
        self.db = self.home / "studio.sqlite3"
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects(
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, gdd TEXT NOT NULL, created TEXT NOT NULL,
                    paused INTEGER NOT NULL DEFAULT 0, workflow TEXT NOT NULL DEFAULT 'web-2d'
                );
                CREATE TABLE IF NOT EXISTS tasks(
                    project TEXT NOT NULL, task TEXT NOT NULL, status TEXT NOT NULL, current TEXT,
                    message TEXT NOT NULL DEFAULT '', PRIMARY KEY(project, task)
                );
                CREATE TABLE IF NOT EXISTS runs(
                    id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL, status TEXT NOT NULL,
                    started TEXT NOT NULL, finished TEXT, owner INTEGER NOT NULL, details TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS artifacts(
                    id TEXT PRIMARY KEY, project TEXT NOT NULL, run TEXT NOT NULL, task TEXT NOT NULL,
                    role TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL, path TEXT NOT NULL,
                    size INTEGER NOT NULL, digest TEXT NOT NULL, created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS inputs(
                    project TEXT NOT NULL, task TEXT NOT NULL, role TEXT NOT NULL, artifact TEXT NOT NULL,
                    PRIMARY KEY(project, task, role)
                );
                CREATE TABLE IF NOT EXISTS reviews(
                    id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL, run TEXT NOT NULL,
                    decision TEXT NOT NULL, reviewer TEXT NOT NULL, note TEXT NOT NULL,
                    artifact TEXT, seconds REAL, created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events(
                    seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, task TEXT, run TEXT,
                    kind TEXT NOT NULL, message TEXT NOT NULL, created TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS events_project ON events(project,seq);
                CREATE INDEX IF NOT EXISTS artifacts_project ON artifacts(project,created);
                CREATE INDEX IF NOT EXISTS runs_project ON runs(project,started);
            """)
            if "workflow" not in {row["name"] for row in db.execute("PRAGMA table_info(projects)")}:
                db.execute("ALTER TABLE projects ADD COLUMN workflow TEXT NOT NULL DEFAULT 'godot-2d'")

    @contextmanager
    def connection(self, write=False):
        db = sqlite3.connect(self.db, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _event(self, db, project, task, run, kind, message):
        db.execute("INSERT INTO events(project,task,run,kind,message,created) VALUES (?,?,?,?,?,?)",
                   (project, task, run, kind, message, now()))

    def _project(self, db, project):
        if not isinstance(project, str) or not SAFE_ID.fullmatch(project):
            raise StudioError("Use a project ID made of lowercase letters, numbers and hyphens.")
        row = db.execute("SELECT * FROM projects WHERE id=?", (project,)).fetchone()
        if row is None:
            raise StudioError(f"Project '{project}' does not exist.")
        return row

    def project_path(self, project):
        with self.connection() as db:
            self._project(db, project)
        return self.home / "projects" / project

    def start_project(self, project, title, gdd, workflow=DEFAULT_WORKFLOW):
        if not isinstance(workflow, str) or workflow not in WORKFLOWS:
            raise StudioError("Choose a supported project workflow.")
        if not isinstance(project, str) or not SAFE_ID.fullmatch(project):
            raise StudioError("Use a project ID made of lowercase letters, numbers and hyphens.")
        if not isinstance(gdd, str) or not gdd.strip() or len(gdd) > 300000:
            raise StudioError("Supply a non-empty GDD of at most 300,000 characters.")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
            raise StudioError("The project title must contain 1–120 characters.")
        with self.connection(write=True) as db:
            if db.execute("SELECT 1 FROM projects WHERE id=?", (project,)).fetchone():
                raise StudioError(f"Project '{project}' already exists.")
            directory = self.home / "projects" / project
            game = directory / "source" / "game"
            game.mkdir(parents=True, exist_ok=True)
            (directory / "source" / "GDD.md").write_text(gdd, encoding="utf-8")
            if workflow == "web-production":
                production = directory / "source" / "production"
                production.mkdir(exist_ok=True)
                shutil.copyfile(ROOT/"workflows"/"pipeline-template.json",production/"pipeline.json")
                shutil.copyfile(ROOT/"workflows"/"blocking-template.json",production/"blocking.json")
            db.execute("INSERT INTO projects(id,title,gdd,created,workflow) VALUES (?,?,?,?,?)",
                       (project, title.strip(), gdd, now(), workflow))
            db.executemany("INSERT INTO tasks(project,task,status) VALUES (?,?,?)",
                           [(project, task, "pending") for task in task_definitions(workflow)])
            self._event(db, project, None, None, "project", "Project opened from the supplied design brief.")
        result = {"project": project, "game_directory": str(game), "source_directory":str(game.parent),
                  "gdd": str(directory / "source" / "GDD.md"), "next": self.next_task(project)}
        if workflow == "web-production":
            result["production_plan"] = str(game.parent/"production"/"pipeline.json")
        return result

    def projects(self):
        with self.connection() as db:
            return json_rows(db.execute("SELECT id,title,created,paused,workflow FROM projects ORDER BY created DESC"))

    def _recover(self, db, project):
        running = db.execute("SELECT * FROM runs WHERE project=? AND status='running'", (project,)).fetchall()
        for row in running:
            if owner_exists(row["owner"]):
                continue
            message = "Previous worker exited during this task. Retry when ready."
            db.execute("UPDATE runs SET status='failed',finished=?,details=? WHERE id=?",
                       (now(), json.dumps({"message": message}), row["id"]))
            db.execute("UPDATE tasks SET status='failed', message=? WHERE project=? AND task=? AND current=?",
                       (message, project, row["task"], row["id"]))
            self._event(db, project, row["task"], row["id"], "failed", message)

    def _task(self, project, task, db=None):
        if db is None:
            with self.connection() as connection:
                return self._task(project, task, connection)
        workflow = self._project(db, project)["workflow"]
        definitions = task_definitions(workflow)
        if not isinstance(task, str) or task not in definitions:
            raise StudioError("Select a task defined by the current project workflow.")
        return definitions[task]

    def _rows(self, db, project):
        return {row["task"]: dict(row) for row in db.execute("SELECT * FROM tasks WHERE project=?", (project,))}

    def has_active_run(self, db, project):
        return db.execute("SELECT 1 FROM runs WHERE project=? AND status='running' LIMIT 1", (project,)).fetchone() is not None

    def _missing(self, db, project, definition):
        present = {row["role"] for row in db.execute("SELECT role FROM inputs WHERE project=? AND task=?",
                                                    (project, definition["id"]))}
        return [name for name in definition.get("files", {}) if name not in present]

    def _task_views(self, db, project):
        states = self._rows(db, project)
        views = []
        for definition in task_definitions(self._project(db, project)["workflow"]).values():
            task = definition["id"]
            state = states[task]
            missing = self._missing(db, project, definition)
            blocked = [dep for dep in definition["dependencies"] if states[dep]["status"] not in STATES_GOOD]
            status = state["status"]
            if status == "pending":
                status = "blocked" if blocked else "needs_input" if missing else "ready"
            views.append({**definition, **state, "status": status, "blocked_by": blocked, "missing": missing})
        return views

    def snapshot(self, project):
        from .tools import capabilities
        with self.connection(write=True) as db:
            info = dict(self._project(db, project))
            self._recover(db, project)
            tasks = self._task_views(db, project)
            events = json_rows(db.execute("SELECT * FROM events WHERE project=? ORDER BY seq DESC LIMIT 100", (project,)))
            runs = json_rows(db.execute("SELECT * FROM runs WHERE project=? ORDER BY started DESC,rowid DESC", (project,)))
            artifacts = json_rows(db.execute("SELECT * FROM artifacts WHERE project=? ORDER BY created DESC,rowid DESC", (project,)))
            reviews = json_rows(db.execute("SELECT * FROM reviews WHERE project=? ORDER BY created DESC,rowid DESC", (project,)))
            inputs = json_rows(db.execute("SELECT * FROM inputs WHERE project=?", (project,)))
        for run in runs:
            run["details"] = json.loads(run["details"])
        for artifact in artifacts:
            del artifact["path"]
            artifact["url"] = f"/artifact/{artifact['id']}"
        brief_artifact = next((artifact for artifact in artifacts if artifact["role"] == "brief"), None)
        builds = [artifact for artifact in artifacts if artifact["kind"] == "build"]
        return {"project": info, "workflow": WORKFLOWS[info["workflow"]]["name"], "tasks": tasks, "events": events,
                "runs": runs, "artifacts": artifacts, "reviews": reviews, "inputs": inputs,
                "builds": builds, "brief_artifact": brief_artifact, "capabilities": capabilities()}

    def next_task(self, project):
        data = self.snapshot(project)
        if data["project"]["paused"]:
            return {"action": "resume_project"}
        active = next((run for run in data["runs"] if run["status"] == "running"), None)
        if active and not any(task["status"] == "running" for task in data["tasks"]):
            return {"action": "wait", "run": active["id"],
                    "task": next(task for task in data["tasks"] if task["id"] == active["task"])}
        for state, action in (("running", "wait"), ("needs_review", "record_review"),
                              ("failed", "inspect_failure"), ("changes_requested", "make_changes"),
                              ("ready", "run_task"), ("needs_input", "submit_artifact")):
            task = next((task for task in data["tasks"] if task["status"] == state and not task["blocked_by"]), None)
            if task:
                source = self.home / "projects" / project / "source"
                result = {"action": action, "task": task, "game_directory":str(source/"game"),
                          "source_directory":str(source)}
                if data["project"]["workflow"] == "web-production":
                    result["production_plan"] = str(source/"production"/"pipeline.json")
                return result
        return {"action": "complete"}

    def events_since(self, project, after):
        with self.connection() as db:
            self._project(db, project)
            return json_rows(db.execute("SELECT * FROM events WHERE project=? AND seq>? ORDER BY seq LIMIT 100",
                                        (project, after)))

    def set_pause(self, project, paused):
        with self.connection(write=True) as db:
            self._project(db, project)
            db.execute("UPDATE projects SET paused=? WHERE id=?", (bool(paused), project))
            message = "Paused scheduling. Active jobs may finish." if paused else "Scheduling resumed."
            self._event(db, project, None, None, "project", message)
        return {"paused": bool(paused)}

    def _store(self, db, project, run, task, role, name, kind, source):
        token = uuid.uuid4().hex
        safe_name = Path(name).name
        root = self.home / "projects" / project / "artifacts" / token
        root.mkdir(parents=True)
        destination = root / safe_name
        digest = read_digest(source)
        shutil.copyfile(source, destination)
        db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (token, project, run, task, role, safe_name, kind, str(destination.relative_to(self.home)),
                    destination.stat().st_size, digest, now()))
        return token

    def artifact(self, artifact_id):
        with self.connection() as db:
            row = db.execute("SELECT * FROM artifacts WHERE id=?", (artifact_id,)).fetchone()
        if not row:
            raise StudioError("Artifact not found.")
        path = (self.home / row["path"]).resolve()
        if not path.is_relative_to(self.home) or not path.is_file():
            raise StudioError("Artifact file is no longer available.")
        return dict(row), path

    def submit_artifact(self, project, task, role, path, name=None):
        from .tools import validate_handoff
        definition = self._task(project, task)
        if role not in definition.get("files", {}):
            raise StudioError(f"'{role}' is not an input for {definition['title']}.")
        source = Path(path).expanduser().resolve()
        filename = Path(name or source.name).name
        requirements = definition["files"][role]
        validate_handoff(source, filename, requirements, role)
        with self.connection(write=True) as db:
            self._project(db, project)
            self._recover(db, project)
            states = self._rows(db, project)
            if self.has_active_run(db, project):
                raise StudioError("Wait for the active tool job before changing project inputs.")
            old = db.execute("""SELECT a.digest,a.id FROM inputs i JOIN artifacts a ON a.id=i.artifact
                              WHERE i.project=? AND i.task=? AND i.role=?""", (project, task, role)).fetchone()
            if old and old["digest"] == read_digest(source):
                return {"artifact": old["id"], "reused": True}
            token = self._store(db, project, "submission", task, role, filename, "input", source)
            db.execute("""INSERT INTO inputs VALUES (?,?,?,?) ON CONFLICT(project,task,role)
                          DO UPDATE SET artifact=excluded.artifact""", (project, task, role, token))
            if old or states[task]["current"]:
                self._invalidate(db, project, task, include=True)
            self._event(db, project, task, None, "submitted", f"{requirements['label']} received.")
        return {"artifact": token, "reused": False}

    def _invalidate(self, db, project, task, include=False):
        affected = [task]
        for candidate, definition in task_definitions(self._project(db, project)["workflow"]).items():
            if candidate != task and any(dep in affected for dep in definition["dependencies"]):
                affected.append(candidate)
        for candidate in affected if include else affected[1:]:
            db.execute("UPDATE tasks SET status='pending',current=NULL,message='' WHERE project=? AND task=?",
                       (project, candidate))

    def _begin(self, project, task, retry):
        definition = self._task(project, task)
        run = uuid.uuid4().hex
        with self.connection(write=True) as db:
            info = self._project(db, project)
            self._recover(db, project)
            states = self._rows(db, project)
            state = states[task]
            if info["paused"]:
                raise StudioError("Resume the project before running a task.")
            if self.has_active_run(db, project):
                raise StudioError("A task is already running for this project.")
            blocked = [dep for dep in definition["dependencies"] if states[dep]["status"] not in STATES_GOOD]
            if blocked:
                raise StudioError("Complete prerequisites first: " + ", ".join(blocked))
            missing = self._missing(db, project, definition)
            if missing:
                raise StudioError("Provide these inputs first: " + ", ".join(missing))
            rows = db.execute("""SELECT a.* FROM inputs i JOIN artifacts a ON a.id=i.artifact
                               WHERE i.project=? AND i.task=?""", (project, task)).fetchall()
            submitted = {row["role"]: (self.home / row["path"], row["name"], row["id"]) for row in rows}
            deps = {dep: states[dep]["current"] for dep in definition["dependencies"]}
            game = self.home / "projects" / project / "source" / "game"
            signature_root = game.parent if definition["kind"].startswith("production_") else game
            signature = stage_signature(definition, signature_root, submitted, deps)
            if info["workflow"] == "web-production" and task in {
                "prototype", "character_design", "art", "rig", "audio", "capture", "playtest", "release"
            }:
                from .blocking import PLAN, blocking_inputs, blocking_path, verify_blocking
                from .production import load_spec
                plan = load_spec(game.parent, PLAN)
                if task == "prototype":
                    blocking = blocking_inputs(game.parent)
                    if blocking:
                        signature = hashlib.sha256(f"{signature}:{blocking[2]}".encode()).hexdigest()
                else:
                    previous = db.execute("SELECT details FROM runs WHERE id=?",
                                          (states["prototype"]["current"],)).fetchone()
                    evidence = json.loads(previous["details"]) if previous else {}
                    if blocking_path(plan) or evidence.get("blocking_fingerprint"):
                        verify_blocking(game.parent, evidence)
            if info["workflow"] == "web-production" and task in {"audio", "capture", "playtest", "release"}:
                from .voiceover import verify_voiceover
                entry = plan.get("voiceover")
                if entry is not None:
                    manifest = verify_voiceover(game.parent, entry)
                    if task == "audio":
                        signature = hashlib.sha256((signature + json.dumps(manifest, sort_keys=True)).encode()).hexdigest()
                    else:
                        previous = db.execute("SELECT details FROM runs WHERE id=?", (states["audio"]["current"],)).fetchone()
                        if not previous or json.loads(previous["details"]).get("voiceover") != manifest:
                            raise StudioError("The packaged speech changed after audio review. Rerun and review audio.")
            if info["workflow"] == "web-production" and task in {"art","rig","capture","playtest","release"}:
                from .pipeline import design_fingerprint
                previous = db.execute("SELECT details FROM runs WHERE id=?", (states["character_design"]["current"],)).fetchone()
                if not previous or json.loads(previous["details"]).get("design_fingerprint") != design_fingerprint(game.parent):
                    raise StudioError("The approved design or animation method changed. Rerun and review character_design.")
            if info["workflow"] == "web-production" and task in {"capture", "playtest", "release"}:
                from .character_production import enabled
                from .pipeline import require_reviewed_runtime, selected_plan
                if enabled(selected_plan(game.parent)):
                    rig_run = db.execute("SELECT details FROM runs WHERE id=?", (states["rig"]["current"],)).fetchone()
                    checks = json.loads(rig_run["details"]).get("integration_checks") if rig_run else None
                    require_reviewed_runtime(game, checks)
            fingerprint = None
            if info["workflow"] == "web-production" and task in {"capture","playtest","release"}:
                from .pipeline import game_fingerprint
                fingerprint = game_fingerprint(game)
            if info["workflow"] == "web-production" and task in {"playtest", "release"}:
                for prerequisite in (["capture"] if task == "playtest" else ["capture","playtest"]):
                    previous = db.execute("SELECT details FROM runs WHERE id=?", (states[prerequisite]["current"],)).fetchone()
                    if not previous or json.loads(previous["details"]).get("game_fingerprint") != fingerprint:
                        raise StudioError("The game changed after " + prerequisite + ". Rerun and review that stage before continuing.")
            if info["workflow"] == "web-production" and task in {"playtest","release"}:
                from .pipeline import cinematic_fingerprint, selected_plan, route_fingerprint
                capture_run=db.execute("SELECT details FROM runs WHERE id=?", (states["capture"]["current"],)).fetchone()
                capture_details = json.loads(capture_run["details"])
                if "visual_assessment_criteria" in capture_details:
                    from .character_production import verify_visual_assessment
                    verify_visual_assessment(game.parent, states["capture"]["current"],
                                             capture_details["motion_rehearsal"],
                                             capture_details["visual_assessment_criteria"])
                if selected_plan(game.parent).get("motion_review") is not None:
                    if capture_details.get("motion_route_fingerprint") != route_fingerprint(game.parent):
                        raise StudioError("Motion rehearsal routes changed. Rerun and review capture.")
                approved_cinematics=capture_details.get("cinematic_fingerprint")
                if selected_plan(game.parent).get("cinematics") or approved_cinematics is not None:
                    if approved_cinematics!=cinematic_fingerprint(game.parent):
                        raise StudioError("The authored cinematic sources changed. Rerender and review capture.")
            if info["workflow"] == "web-production" and task == "release":
                from .pipeline import route_fingerprint
                test_run = db.execute("SELECT details FROM runs WHERE id=?", (states["playtest"]["current"],)).fetchone()
                if json.loads(test_run["details"]).get("route_fingerprint") != route_fingerprint(game.parent):
                    raise StudioError("The independent test routes changed. Rerun and review playtest.")
            if state["current"] and state["status"] in (*STATES_GOOD, "needs_review"):
                old = db.execute("SELECT details FROM runs WHERE id=?", (state["current"],)).fetchone()
                identical = old and json.loads(old["details"]).get("signature") == signature
                if identical and not retry:
                    return {"run": state["current"], "status": state["status"], "reused": True}
                self._invalidate(db, project, task)
            db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?)",
                       (run, project, task, "running", now(), None, os.getpid(), "{}"))
            db.execute("UPDATE tasks SET status='running',current=?,message=? WHERE project=? AND task=?",
                       (run, "Task started.", project, task))
            self._event(db, project, task, run, "running", f"{definition['title']} started.")
        return {"run": run, "submitted": submitted, "dependencies": deps, "signature": signature, "game_fingerprint": fingerprint}

    def run_task(self, project, task, retry=False, begun=None):
        from .tools import execute_task
        begun = begun or self._begin(project, task, retry)
        if begun.get("reused"):
            return begun
        run = begun["run"]
        project_root = self.home / "projects" / project
        scratch = project_root / "runs" / run
        scratch.mkdir(parents=True)
        message = "Checks passed."
        definition = self._task(project, task)
        details = {"inputs": {role: data[2] for role, data in begun["submitted"].items()},
                   "dependencies": begun["dependencies"], "workflow_version": definition["workflow_version"],
                   "signature": begun["signature"]}
        outputs = []
        try:
            outputs, report = execute_task(definition, project_root, scratch, begun["submitted"])
            details.update(report)
            if definition["workflow_id"] == "web-production" and task in {"capture","playtest","release"}:
                from .pipeline import game_fingerprint
                details["game_fingerprint"] = game_fingerprint(project_root/"source"/"game")
                if details["game_fingerprint"] != begun["game_fingerprint"]:
                    raise StageError("Game files changed while the tool was running. Rerun this stage.", outputs, details)
            state = "needs_review" if definition.get("review") else "validated"
            if state == "needs_review":
                message = "Checks passed. Ready for review."
        except StageError as exc:
            outputs = exc.outputs
            details.update(exc.report)
            message = str(exc)
            state = "failed"
        except Exception as exc:
            message = str(exc)
            state = "failed"
        details["message"] = message
        log = scratch / "tool.log"
        if log.exists():
            outputs.append(("log", "Tool log.txt", "log", log))
        with self.connection(write=True) as db:
            artifacts = [self._store(db, project, run, task, role, name, kind, path)
                         for role, name, kind, path in outputs]
            db.execute("UPDATE runs SET status=?,finished=?,details=? WHERE id=?",
                       (state, now(), json.dumps(details), run))
            db.execute("UPDATE tasks SET status=?,message=? WHERE project=? AND task=?",
                       (state, message, project, task))
            self._event(db, project, task, run, state, message)
        return {"run": run, "status": state, "artifacts": artifacts, **details}

    def record_review(self, project, task, run, decision, note, reviewer="Developer", artifact=None, seconds=None):
        self._task(project, task)
        if decision not in ("approve", "changes"):
            raise StudioError("Choose approve or changes.")
        if not isinstance(note, str) or len(note) > 12000 or (decision == "changes" and not note.strip()):
            raise StudioError("Describe the changes requested in at most 12,000 characters.")
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 100:
            raise StudioError("Enter a name for the reviewer.")
        if seconds is not None and (not isinstance(seconds, (int, float)) or not 0 <= seconds <= 36000):
            raise StudioError("Enter a valid capture timestamp in seconds.")
        with self.connection(write=True) as db:
            info = self._project(db, project)
            row = self._rows(db, project)[task]
            if row["current"] != run or not (row["status"] == "needs_review" or
                                                 (row["status"] == "approved" and decision == "changes")):
                raise StudioError("This run is no longer waiting for review. Refresh for its current state.")
            if artifact and not db.execute("SELECT 1 FROM artifacts WHERE id=? AND project=? AND run=?",
                                           (artifact, project, run)).fetchone():
                raise StudioError("Choose an artifact from this run.")
            if task == "prototype" and info["workflow"] == "web-production":
                details = json.loads(db.execute("SELECT details FROM runs WHERE id=?", (run,)).fetchone()["details"])
                if "blocking_fingerprint" in details:
                    from .blocking import verify_assessment, verify_blocking
                    source = self.home / "projects" / project / "source"
                    if decision == "approve":
                        verify_blocking(source, details, current_game=True)
                    assessment = verify_assessment(source, run, details, decision)
                    if assessment:
                        from .tools import record
                        snapshot = record(source.parent / "runs" / run, "blocking-assessment-reviewed.json", assessment)
                        self._store(db, project, run, task, "blocking_assessment", "Reviewed blocking assessment.json",
                                    "report", snapshot)
                        if decision == "changes":
                            diagnosis = assessment["diagnosis"]
                            details["blocking_revision"] = diagnosis
                            db.execute("UPDATE runs SET details=? WHERE id=?", (json.dumps(details), run))
            if task == "capture" and decision == "approve":
                details = json.loads(db.execute("SELECT details FROM runs WHERE id=?", (run,)).fetchone()["details"])
                if "visual_assessment_criteria" in details:
                    from .character_production import verify_visual_assessment
                    source = self.home / "projects" / project / "source"
                    verify_visual_assessment(source, run, details["motion_rehearsal"],
                                             details["visual_assessment_criteria"])
            db.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (uuid.uuid4().hex, project, task, run, decision, reviewer.strip(), note.strip(),
                        artifact, seconds, now()))
            status = "approved" if decision == "approve" else "changes_requested"
            db.execute("UPDATE tasks SET status=?, message=? WHERE project=? AND task=?",
                       (status, note, project, task))
            db.execute("UPDATE runs SET status=? WHERE id=?", (status, run))
            if decision == "changes":
                self._invalidate(db, project, task)
            self._event(db, project, task, run, status, f"{reviewer.strip()} " +
                        ("approved this version." if decision == "approve" else "requested changes."))
        return {"status": status}
