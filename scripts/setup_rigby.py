#!/usr/bin/env python3
"""Fetch the verified Rigby2D source release and install its local dependencies."""
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/".tools"/"rigby2d"
RELEASE="v0.6.2"
COMMIT="5ff59363a6d85ee125d3dd7f94b84fcc2280ad45"
REPO="https://github.com/jaisurya-dev-art/rigby2d.git"


def run(args,cwd=ROOT):
    subprocess.run(args,cwd=cwd,check=True)


def main():
    if not TARGET.exists():
        TARGET.parent.mkdir(parents=True,exist_ok=True)
        run(["git","clone","--depth","1","--branch",RELEASE,"--filter=blob:none","--sparse",REPO,str(TARGET)])
        run(["git","sparse-checkout","set","src","bin"],TARGET)
    checkout=subprocess.check_output(["git","rev-parse","HEAD"],cwd=TARGET,text=True).strip()
    if checkout!=COMMIT:
        raise SystemExit("The existing Rigby2D installation has a different revision. Select it with RIGBY2D_ROOT or install the verified release separately.")
    run(["npm","ci","--ignore-scripts","--no-audit","--no-fund"])
    run(["node",str(TARGET/"bin/rigby.js"),"--help"])


if __name__=="__main__":
    main()
