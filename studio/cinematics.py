"""Render editable animation scenes into reviewed, browser-consumable cutscenes."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import zipfile

from .production import local_file, require
from .runner import StageError, read_digest
from .tools import command, executable, record

EDITORS = {"opentoonz": {".tnz"}, "synfig": {".sif", ".sifz", ".sfg"}}


def scene_spec(root, spec, editor):
    source = local_file(root, spec.get("source"), EDITORS[editor])
    fps = spec.get("fps")
    interval = spec.get("frames")
    require(type(fps) is int and 1 <= fps <= 60, "Provide the authored scene frame rate (1–60 fps).")
    require(isinstance(interval, list) and len(interval) == 2 and all(type(n) is int for n in interval)
            and 1 <= interval[0] <= interval[1] and interval[1]-interval[0]+1 <= 1800,
            "Provide a one-based inclusive frame range of at most 1800 frames.")
    require("expect_motion" not in spec or type(spec["expect_motion"]) is bool,"expect_motion must be a boolean.")
    resources = spec.get("resources", [])
    require(isinstance(resources, list) and len(resources) <= 1000, "List project-relative scene resource files.")
    files = [source, *(local_file(root, name) for name in resources)]
    audio = local_file(root, spec["audio"], {".wav", ".mp3", ".ogg", ".flac", ".m4a"}) if spec.get("audio") else None
    if audio and audio not in files:
        files.append(audio)
    return source, fps, interval, list(dict.fromkeys(files)), audio


def editor_command(editor, binary, source, output, fps, interval):
    first, last = interval
    if editor == "opentoonz":
        return [binary, str(source), "-o", str(output), "-range", str(first), str(last), "-step", "1"]
    # Synfig's timeline starts at frame 0, while the studio plan is one based.
    return [binary, str(source), "-t", "png", "--fps", str(fps),
            "--begin-time", f"{first-1}f", "--end-time", f"{last-1}f", "-o", str(output)]


def synfig_environment(binary):
    """The macOS app bundles its own plugins and module configuration."""
    base = Path(binary).resolve().parent.parent
    config = base / "etc/synfig_modules.cfg"
    if not config.is_file():
        return None
    return {**os.environ, "SYNFIG_ROOT": str(base)+"/", "SYNFIG_MODULE_LIST": str(config),
            "FONTCONFIG_PATH": str(base/"etc/fonts"), "PATH": str(base/"bin")+os.pathsep+os.environ.get("PATH","")}


def ordered_frames(folder, expected):
    from PIL import Image
    files = sorted(folder.glob("*.png"))
    numbered = []
    for path in files:
        match = re.fullmatch(r"frame[._-]?(\d+)\.png", path.name, re.IGNORECASE)
        if match:
            numbered.append((int(match.group(1)),path))
    if expected == 1 and len(files) == 1:
        paths = files
    else:
        numbered.sort()
        require(len(numbered) == expected and len(files) == expected,
                f"Editor rendered {len(files)} PNG frames, expected {expected}.")
        numbers = [i for i,_ in numbered]
        require(numbers == list(range(numbers[0],numbers[0]+expected)), "Rendered frames have gaps or duplicate indices.")
        paths = [p for _,p in numbered]
    dimensions = None
    for path in paths:
        with Image.open(path) as image:
            require(image.format=="PNG","Editor output is not PNG.")
            size=image.size
            require(16<=size[0]<=4096 and 16<=size[1]<=4096,"Frame dimensions are outside the supported range.")
            require(dimensions is None or dimensions==size,"Rendered frames have inconsistent dimensions.")
            dimensions=size
            image.verify()
    require(dimensions is not None, "The editor did not render usable PNG frames.")
    return paths,dimensions


def render_cinematic(root,spec,scratch,log,editor):
    root=root.resolve()
    source,fps,interval,files,audio=scene_spec(root,spec,editor)
    binary=executable(editor)
    rendered=scratch/"rendered"
    rendered.mkdir()
    expected=interval[1]-interval[0]+1
    args=editor_command(editor,binary,source,rendered/"frame.png",fps,interval)
    env=synfig_environment(binary) if editor=="synfig" else None
    cwd=Path(binary).resolve().parent.parent if env else source.parent
    if editor=="opentoonz" and (opentoonz_root:=os.getenv("OPENTOONZ_ROOT")):
        args.extend(["-TOONZROOT",str(Path(opentoonz_root).expanduser().resolve())])
    command(args,log,cwd=cwd,timeout=240,env=env)
    frames,dimensions=ordered_frames(rendered,expected)
    # Renumber inside the run directory so FFmpeg can consume either editor's numbering.
    sequence=scratch/"sequence"
    sequence.mkdir()
    for number,path in enumerate(frames):
        path.rename(sequence/f"{number:06d}.png")
    preview=scratch/"preview.png"
    shutil.copyfile(sequence/f"{expected//2:06d}.png",preview)
    video=scratch/"cinematic.mp4"
    args=[executable("ffmpeg"),"-y","-hide_banner","-loglevel","error","-framerate",str(fps),
          "-i",str(sequence/"%06d.png")]
    if audio:
        args.extend(["-i",str(audio),"-map","0:v:0","-map","1:a:0","-af","apad","-c:a","aac","-b:a","160k"])
    else:
        args.append("-an")
    args.extend(["-frames:v",str(expected),"-t",f"{expected/fps:.9f}","-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2",
                 "-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-map_metadata","-1","-movflags","+faststart",str(video)])
    command(args,log,timeout=180)
    probe=command([executable("ffprobe"),"-v","error","-count_frames","-show_streams","-show_format",
                   "-of","json",str(video)],log)
    data=json.loads(probe[probe.index("{"):])
    streams=data.get("streams",[])
    stream=next((s for s in streams if s.get("codec_type")=="video"),{})
    actual=int(stream.get("nb_read_frames",0))
    rate=stream.get("avg_frame_rate","0/1")
    numerator,denominator=map(int,rate.split("/"))
    duration=float(data["format"]["duration"])
    checks=[{"id":"frame_count","passed":actual==expected,"actual":actual,"expected":expected},
            {"id":"frame_rate","passed":denominator>0 and abs(numerator/denominator-fps)<.001,"actual":rate,"expected":fps},
            {"id":"duration","passed":abs(duration-expected/fps)<=1/fps+.02,"actual":duration,"expected":expected/fps},
            {"id":"audio_track","passed":any(s.get("codec_type")=="audio" for s in streams)==bool(audio)}]
    from PIL import Image
    distinct=set()
    for frame in sequence.glob("*.png"):
        with Image.open(frame) as image:
            distinct.add(hashlib.sha256(image.convert("RGBA").tobytes()).digest())
    checks.append({"id":"motion_frames","passed":len(distinct)>1 or spec.get("expect_motion") is False,
                   "actual":len(distinct),"expected":"Multiple distinct rendered frames unless an intentional hold is specified."})
    sheet=scratch/"contact-sheet.jpg"
    review=Image.new("RGB",(3*324+4,2*204+4),(21,30,44))
    for i in range(6):
        index=round(i*(expected-1)/5)
        with Image.open(sequence/f"{index:06d}.png") as frame:
            frame=frame.convert("RGBA")
            frame.thumbnail((320,196))
            x=4+(i%3)*324+(320-frame.width)//2
            y=4+(i//3)*204+(196-frame.height)//2
            review.paste(frame,(x,y),frame)
    review.save(sheet,quality=90)
    package=scratch/"cinematic-source.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            archive.write(file,file.relative_to(root))
        archive.writestr("cinematic-spec.json",json.dumps(spec,indent=2))
    report={"editor":editor,"source":source.relative_to(root).as_posix(),"fps":fps,"frames":actual,
            "duration":duration,"dimensions":list(dimensions),"audio":bool(audio),"distinct_frames":len(distinct),"checks":checks,
            "video_sha256":read_digest(video),
            "evidence":"Local editor render, decoded frame count, timing, browser-ready MP4 and visual review evidence."}
    outputs=[("cinematic_source","Editable cinematic project.zip","asset",package),
             ("cinematic_video","Cinematic.mp4","video",video),("cinematic_preview","Cinematic preview.png","image",preview),
             ("cinematic_sheet","Cinematic contact sheet.jpg","image",sheet),
             ("cinematic_report","Cinematic inspection.json","report",record(scratch,"cinematic-report.json",report))]
    shutil.rmtree(sequence)
    shutil.rmtree(rendered)
    if not all(check["passed"] for check in checks):
        raise StageError("Rendered cinematic failed the media checks.",outputs,report)
    return outputs,report
