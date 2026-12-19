#!/usr/bin/env python3
"""Prepare the repository's local dependencies and start the control center."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
PILLOW = "12.3.0"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--home", type=Path)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    environment = TOOLS / "python"
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        venv.EnvBuilder(with_pip=True).create(environment)
    pillow_ready = subprocess.run(
        [python, "-c", f"import PIL; raise SystemExit(PIL.__version__ != {PILLOW!r})"],
        capture_output=True,
    ).returncode == 0
    if not pillow_ready:
        run(python, "-m", "pip", "install", f"Pillow=={PILLOW}")
    if all(shutil.which(tool) for tool in ("node", "npm", "git")):
        installed = TOOLS / "rigby2d" / "bin" / "rigby.js"
        package_lock = ROOT / "package-lock.json"
        npm_lock = ROOT / "node_modules" / ".package-lock.json"
        if not installed.is_file() or not npm_lock.is_file() or npm_lock.stat().st_mtime < package_lock.stat().st_mtime:
            try:
                run(python, ROOT / "scripts/setup_rigby.py")
            except subprocess.CalledProcessError:
                print("Rigby2D setup failed. The control center can show the available tools.", file=sys.stderr)
    else:
        print("Install Node.js with npm and Git to enable the Rigby2D setup.", file=sys.stderr)
    if args.prepare_only:
        run(python, ROOT / "studioctl.py", "doctor")
        return
    command = [str(python), str(ROOT / "studioctl.py")]
    if args.home:
        command.extend(["--home", str(args.home.resolve())])
    command.extend(["serve", "--port", str(args.port)])
    os.execv(str(python), command)


if __name__ == "__main__":
    main()
