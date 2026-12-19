"""Populate a reference project using the same runner as the dashboard."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.runner import Studio

REFERENCE = Path(__file__).resolve().parent / "first-game"
PROJECT = "skyline-relay"


def load(studio, refresh=False):
    exists = any(project["id"] == PROJECT for project in studio.projects())
    if exists and not refresh:
        return
    gdd = (REFERENCE / "GDD.md").read_text()
    if not exists:
        studio.start_project(PROJECT, "Skyline Relay", gdd, "godot-2d")
    directory = studio.project_path(PROJECT) / "source" / "game"
    shutil.copytree(REFERENCE / "game", directory, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".godot", "*.tmp", ".DS_Store"))
    studio.submit_artifact(PROJECT, "brief", "brief", REFERENCE / "GDD.md")
    with tempfile.TemporaryDirectory() as temporary:
        archive = Path(temporary) / "Courier source art.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as out:
            for name in ("make_art.py", "split_courier.py", "courier-parts-v2.png", "PROMPTS.md", "PROVENANCE.json"):
                out.write(REFERENCE / "source-art" / name, name)
            for name in sorted(asset.name for asset in (REFERENCE / "game" / "art").glob("courier-*-v2.png")):
                out.write(REFERENCE / "game" / "art" / name, f"parts/{name}")
            out.write(REFERENCE / "game" / "courier.gd", "rig/courier.gd")
            out.write(REFERENCE / "game" / "performance.gd", "rig/performance.gd")
        for role, file in (
            ("concept", REFERENCE / "source-art" / "courier-concept.webp"),
            ("art_source", archive),
            ("provenance", REFERENCE / "source-art" / "PROVENANCE.json")
        ):
            studio.submit_artifact(PROJECT, "art", role, file)
    studio.submit_artifact(PROJECT, "audio", "cue", REFERENCE / "game" / "art" / "grip.wav")
    studio.submit_artifact(PROJECT, "audio", "cue_sheet", REFERENCE / "CUES.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home")
    parser.add_argument("--prepare", action="store_true", help="Prepare and validate through rig and audio.")
    parser.add_argument("--refresh-example", action="store_true", help="Update this reference project from the shipped source.")
    args = parser.parse_args()
    studio = Studio(args.home)
    load(studio, refresh=args.refresh_example)
    if args.prepare:
        for task in ("brief", "prototype", "art", "rig", "audio"):
            result = studio.run_task(PROJECT, task)
            print(f"{task}: {result['status']}", flush=True)
            if result["status"] == "failed":
                print(result["message"], file=sys.stderr)
                return 1
            if result["status"] == "needs_review":
                studio.record_review(PROJECT, task, result["run"], "approve",
                                     "Reference example decision recorded by its author for this demonstration.",
                                     "Reference author")
    print(f"Example ready in {studio.home}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
