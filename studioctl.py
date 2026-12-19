#!/usr/bin/env python3
"""Use the toolkit from a terminal, dashboard, or AI client."""
import argparse
import json
from pathlib import Path
import sys

from studio.runner import Studio, StudioError, DEFAULT_WORKFLOW
from studio.tools import capabilities


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--home", help="Production workspace directory (default .studio).")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Check Godot, media tools, and image handoff availability.")
    commands.add_parser("projects", help="List your projects.")
    new = commands.add_parser("new", help="Open a project from a GDD.")
    new.add_argument("project")
    new.add_argument("--title", required=True)
    new.add_argument("--gdd", type=Path, required=True)
    new.add_argument("--workflow", choices=["web-production", "web-2d", "godot-2d"], default=DEFAULT_WORKFLOW)
    for name in ("status", "next", "pause", "resume"):
        commands.add_parser(name).add_argument("project")
    submit = commands.add_parser("submit", help="Import a task artifact.")
    submit.add_argument("project")
    submit.add_argument("task")
    submit.add_argument("role")
    submit.add_argument("path", type=Path)
    run = commands.add_parser("run", help="Run a task and return its output.")
    run.add_argument("project")
    run.add_argument("task")
    run.add_argument("--retry", action="store_true")
    production = commands.add_parser("produce", help="Run a reusable production adapter.")
    production.add_argument("project")
    production.add_argument("operation", choices=["character_review","build_rig","render_rig","rigby_author","synfig_render","opentoonz_render","blender_author","blender_export","spine_export","browser_route","speech_generate"])
    production.add_argument("specification")
    review = commands.add_parser("review", help="Record a decision about a specific run.")
    review.add_argument("project")
    review.add_argument("task")
    review.add_argument("run")
    review.add_argument("decision", choices=["approve", "changes"])
    review.add_argument("--note", default="")
    review.add_argument("--reviewer", default="Developer")
    review.add_argument("--artifact")
    review.add_argument("--seconds", type=float)
    artifact = commands.add_parser("artifact", help="Locate a stored artifact on disk.")
    artifact.add_argument("id")
    dashboard = commands.add_parser("serve", help="Open the local control center.")
    dashboard.add_argument("--port", type=int, default=8790)
    commands.add_parser("mcp", help="Expose the production tools over MCP stdio.")
    return cli


def main():
    args = parser().parse_args()
    try:
        studio = Studio(args.home)
        action = args.command
        if action == "doctor":
            value = capabilities()
        elif action == "projects":
            value = studio.projects()
        elif action == "new":
            value = studio.start_project(args.project, args.title, args.gdd.read_text(encoding="utf-8"), args.workflow)
        elif action == "status":
            value = studio.snapshot(args.project)
        elif action == "next":
            value = studio.next_task(args.project)
        elif action in ("pause", "resume"):
            value = studio.set_pause(args.project, action == "pause")
        elif action == "submit":
            value = studio.submit_artifact(args.project, args.task, args.role, args.path)
        elif action == "run":
            value = studio.run_task(args.project, args.task, args.retry)
        elif action == "produce":
            from studio.production import produce
            value = produce(studio, args.project, args.operation, args.specification)
        elif action == "review":
            value = studio.record_review(args.project, args.task, args.run, args.decision, args.note,
                                         args.reviewer, args.artifact, args.seconds)
        elif action == "artifact":
            value = {"path": str(studio.artifact(args.id)[1])}
        elif action == "serve":
            from studio.server import serve
            serve(studio, args.port)
            return 0
        elif action == "mcp":
            from studio.mcp import serve_mcp
            serve_mcp(studio)
            return 0
        print(json.dumps(value, indent=2, ensure_ascii=False))
        return 1 if isinstance(value, dict) and value.get("status") == "failed" else 0
    except (StudioError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
