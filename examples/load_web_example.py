"""Open the web reference game in a local toolkit workspace."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.runner import Studio

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web-game"
ART = ROOT / "first-game" / "source-art"
PROJECT = "skyline-relay-web"


def load(studio):
    if not any(project["id"] == PROJECT for project in studio.projects()):
        studio.start_project(PROJECT, "Skyline Relay · Web", (WEB / "GDD.md").read_text(), "web-2d")
    game = studio.project_path(PROJECT) / "source" / "game"
    shutil.copytree(WEB / "game", game, dirs_exist_ok=True)
    shutil.copytree(WEB / "production", game.parent / "production", dirs_exist_ok=True)
    shutil.copytree(ROOT / "character-development", game.parent / "character-development", dirs_exist_ok=True)
    studio.submit_artifact(PROJECT, "brief", "brief", WEB / "GDD.md")
    with tempfile.TemporaryDirectory() as scratch:
        package = Path(scratch) / "Courier rig source.zip"
        with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as out:
            for name in ("PROMPTS.md", "PROVENANCE.json", "courier-parts-v2.png", "split_courier.py"):
                out.write(ART / name, name)
            out.write(game / "rig.js", "rig.js")
            for part in sorted((game / "art").glob("courier-*.png")):
                out.write(part, f"parts/{part.name}")
        studio.submit_artifact(PROJECT, "art", "concept", ART / "courier-concept.webp")
        studio.submit_artifact(PROJECT, "art", "art_source", package)
        studio.submit_artifact(PROJECT, "art", "provenance", ART / "PROVENANCE.json")
    studio.submit_artifact(PROJECT, "audio", "cue", game / "art" / "grip.wav")
    studio.submit_artifact(PROJECT, "audio", "cue_sheet", ROOT / "first-game" / "CUES.md")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--home")
    cli.add_argument("--prepare", action="store_true")
    args = cli.parse_args()
    studio = Studio(args.home)
    load(studio)
    if args.prepare:
        for task in ("brief", "prototype", "art", "rig", "audio"):
            completed = studio.run_task(PROJECT, task)
            print(task, completed["status"], completed.get("message", ""), flush=True)
            if completed["status"] == "failed":
                return 1
            if completed["status"] == "needs_review":
                studio.record_review(PROJECT, task, completed["run"], "approve",
                                     "Approved for this reference exercise by its author. Developer review remains separate.",
                                     "Reference author")
    print(studio.project_path(PROJECT), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
