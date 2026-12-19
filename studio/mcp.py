"""Local MCP stdio adapter for the shared runner."""
import json
import sys

from .runner import StudioError
from .tools import capabilities


def tool(name, description, required=(), **fields):
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "additionalProperties": False, "required": list(required), "properties": fields
    }}


STRING = {"type": "string"}
BOOLEAN = {"type": "boolean"}
TOOLS = [
    tool("list_projects", "List existing game projects."),
    tool("check_tools", "Check available JavaScript browser, media, and legacy project tools."),
    tool("start_project", "Open a project with GDD text and return the first production task.",
         ("project", "title", "gdd"), project=STRING, title=STRING, gdd=STRING),
    tool("next_task", "Find the next actionable production task and its required evidence.",
         ("project",), project=STRING),
    tool("project_status", "Read project state, current tasks, artifacts, test evidence and review history.",
         ("project",), project=STRING),
    tool("submit_artifact", "Validate a local file and attach it as a named task input.",
         ("project", "task", "role", "path"), project=STRING, task=STRING, role=STRING, path=STRING),
    tool("run_task", "Run a production task and return its artifact IDs and checks. Use retry to rerun.",
         ("project", "task"), project=STRING, task=STRING, retry=BOOLEAN),
    tool("production_tool", "Review planned character model and key poses at gameplay scale, build or render a weighted character rig, author and render a Rigby2D skeletal project, author an editable Blender armature and clips, export with Blender or Spine, render editable Synfig or OpenToonz scenes into reviewed cutscenes, generate project speech clips with speech_generate (neural Azure or local draft), or independently test a browser route. Specification is project-relative JSON.",
         ("project","operation","specification"), project=STRING, operation=STRING, specification=STRING),
    tool("artifact_path", "Locate a saved artifact so it can be opened for review.", ("artifact",), artifact=STRING),
    tool("record_review", "Record a developer's explicit decision on a particular run. Use their feedback as the note.",
         ("project", "task", "run", "decision", "note"), project=STRING, task=STRING, run=STRING,
         decision={"type": "string", "enum": ["approve", "changes"]}, note=STRING, reviewer=STRING,
         artifact=STRING, seconds={"type": "number"}),
    tool("pause_project", "Pause or resume scheduling. A running task may finish.",
         ("project", "paused"), project=STRING, paused=BOOLEAN)
]


def serve_mcp(studio):
    from .production import produce
    methods = {
        "production_tool": lambda **args: produce(studio, **args),
        "list_projects": studio.projects, "check_tools": capabilities, "start_project": studio.start_project,
        "next_task": studio.next_task, "project_status": studio.snapshot, "submit_artifact": studio.submit_artifact,
        "run_task": studio.run_task, "record_review": studio.record_review, "pause_project": studio.set_pause,
        "artifact_path": lambda artifact: {"path": str(studio.artifact(artifact)[1])}
    }
    schemas = {item["name"]: item["inputSchema"] for item in TOOLS}
    initialized = False
    for line in sys.stdin:
        request_id = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON-RPC object.")
            if "id" not in request:
                continue
            request_id = request["id"]
            method = request.get("method")
            params = request.get("params", {})
            error = None
            if method == "initialize":
                version = params.get("protocolVersion", "2025-11-25")
                supported = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
                result = {"protocolVersion": version if version in supported else "2025-11-25",
                          "serverInfo": {"name": "game-development-toolkit", "version": "1.0.0"},
                          "capabilities": {"tools": {"listChanged": False}}}
                initialized = True
            elif method == "ping":
                result = {}
            elif initialized and method == "tools/list":
                result = {"tools": TOOLS}
            elif initialized and method == "tools/call":
                name = params.get("name")
                args = params.get("arguments", {})
                try:
                    if name not in methods:
                        raise StudioError("Unknown production tool.")
                    schema = schemas[name]
                    if not isinstance(args, dict) or set(args) - schema["properties"].keys():
                        raise StudioError("Unexpected tool arguments.")
                    if set(schema["required"]) - args.keys():
                        raise StudioError("Required tool arguments are missing.")
                    for key, arg in args.items():
                        expected = schema["properties"][key]["type"]
                        if not isinstance(arg, {"string": str, "boolean": bool, "number": (float, int)}[expected]):
                            raise StudioError(f"Invalid type for {key}.")
                    value = methods[name](**args)
                    result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}]}
                    if isinstance(value, dict) and value.get("status") == "failed":
                        result["isError"] = True
                except (StudioError, OSError, ValueError) as exc:
                    result = {"isError": True, "content": [{"type": "text", "text": str(exc)}]}
            else:
                error = {"code": -32601, "message": "Method not found or server not initialized."}
            response = {"jsonrpc": "2.0", "id": request_id}
            response.update({"error": error} if error else {"result": result})
        except (ValueError, TypeError, AttributeError):
            response = {"jsonrpc": "2.0", "id": request_id,
                        "error": {"code": -32600, "message": "Malformed JSON-RPC request."}}
        print(json.dumps(response, ensure_ascii=False), flush=True)
