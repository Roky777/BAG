"""Render project-local dialogue into reviewable, portable speech assets."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import wave
import xml.etree.ElementTree as ET
import zipfile

from .runner import StudioError, read_digest
from .production import ident, local_file, require
from .tools import command, executable, record

LOCALE = re.compile(r"^[a-z]{2,3}-[A-Z]{2}$")
VOICE = re.compile(r"^[a-zA-Z0-9-]{1,100}$")
NS = "http://www.w3.org/2001/10/synthesis"
MSTTS = "https://www.w3.org/2001/mstts"
STYLE = re.compile(r"^[a-z][a-z0-9-]{0,49}$")
ET.register_namespace("mstts", MSTTS)
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
ROLES = {"dialogue", "narration", "word", "sentence", "phoneme", "rhythm"}


def azure_login():
    region = os.getenv("AZURE_SPEECH_REGION", "")
    key = os.getenv("AZURE_SPEECH_KEY", "")
    require(bool(key and re.fullmatch(r"[a-z0-9]{2,40}", region)),
            "Configure AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in the BAG server environment.")
    return region, key


def voice_capabilities():
    region = os.getenv("AZURE_SPEECH_REGION", "")
    configured = bool(os.getenv("AZURE_SPEECH_KEY") and re.fullmatch(r"[a-z0-9]{2,40}", region))
    say = shutil.which("say")
    return {
        "azure_speech": {"available": configured, "path": None, "version": "Azure Speech REST v1",
                         "message": "Neural multilingual speech. Credentials configured; generation verifies access." if configured
                         else "Configure AZURE_SPEECH_KEY and AZURE_SPEECH_REGION for production-quality speech."},
        "local_speech": {"available": bool(say), "path": say, "version": "macOS speech" if say else None,
                         "message": "Offline draft voiceover with installed system voices." if say else "macOS say unavailable."},
    }


def validated_lines(spec):
    require(spec.get("version") == 1, "Voiceover specification version must be 1.")
    provider = spec.get("provider")
    require(provider in ("azure", "local", "recorded"), "Choose azure, local or recorded speech.")
    voices = spec.get("voices", {})
    require(isinstance(voices, dict), "Provide named voice profiles.")
    lines = spec.get("lines")
    require(isinstance(lines, list) and 1 <= len(lines) <= 200, "Provide 1–200 speech lines per batch.")
    ids = set()
    for line in lines:
        require(isinstance(line, dict) and ident(line.get("id")) and line["id"] not in ids,
                "Each speech line must have a unique identifier.")
        ids.add(line["id"])
        require(line.get("role") in ROLES, "Choose a speech role.")
        require(isinstance(line.get("text"), str) and 0 < len(line["text"].strip()) <= 2000,
                "Supply a readable transcript of at most 2,000 characters.")
        direction = line.get("direction", "")
        require(isinstance(direction, str) and len(direction) <= 1000, "Voice direction must be text of at most 1,000 characters.")
        if line.get("recording"):
            require(isinstance(line["recording"], str), "Name a project-relative recorded voice asset.")
            continue
        require(provider != "recorded", "Recorded speech needs an audio recording for every line.")
        profile = voices.get(line.get("speaker"))
        require(isinstance(profile, dict), "Select a named voice profile for each synthesized line.")
        segments = line.get("segments")
        require(isinstance(segments, list) and 1 <= len(segments) <= 24, "Provide 1–24 spoken segments.")
        for segment in segments:
            require(isinstance(segment, dict) and isinstance(segment.get("locale"), str)
                    and LOCALE.fullmatch(segment["locale"]), "Each segment needs a valid locale.")
            text = segment.get("text")
            require(isinstance(text, str) and 0 < len(text.strip()) <= 2000, "Each segment needs spoken text.")
            rate = segment.get("rate", 100)
            pause = segment.get("pause_ms", 0)
            require(type(rate) is int and 60 <= rate <= 130 and type(pause) is int and 0 <= pause <= 3000,
                    "Rate must be 60–130 percent and pause 0–3000 ms.")
            pitch = segment.get("pitch", 0)
            volume = segment.get("volume", 0)
            require(type(pitch) is int and -20 <= pitch <= 20 and type(volume) is int and -30 <= volume <= 15,
                    "Pitch must be -20–20 percent and volume -30–15 percent.")
            style = segment.get("style")
            degree = segment.get("style_degree", 1)
            require(type(degree) in (int, float) and 0.01 <= degree <= 2,
                    "Expression intensity must be 0.01–2.")
            require(style is not None or "style_degree" not in segment, "Expression intensity needs a speaking style.")
            if style is not None:
                require(provider == "azure" and isinstance(style, str) and STYLE.fullmatch(style)
                        and isinstance(profile.get("styles"), list) and style in profile["styles"],
                        "Use an Azure speaking style supported by the selected voice and declared in its profile.")
                require(line["role"] not in {"word", "sentence", "phoneme"}, "Reading models use neutral expression.")
            if provider == "local":
                require(not pitch and not volume, "Local draft speech supports only rate and pauses.")
            ipa = segment.get("ipa")
            if ipa is not None:
                require(provider == "azure" and isinstance(ipa, str) and 0 < len(ipa) <= 80
                        and not any(c.isspace() for c in ipa), "IPA requires Azure or an imported recording.")
            if provider == "azure":
                require(isinstance(profile.get("azure"), str) and VOICE.fullmatch(profile["azure"]),
                        "Name the Azure neural voice for this speaker.")
            else:
                local = profile.get("local", {})
                require(isinstance(local, dict) and isinstance(local.get(segment["locale"]), str)
                        and 0 < len(local[segment["locale"]]) <= 100
                        and not local[segment["locale"]].startswith("-"), "Map each locale to an installed local voice.")
        require(sum(len(s["text"]) for s in segments) <= 2500, "Keep each line below 2,500 spoken characters.")
        if line["role"] == "phoneme":
            require(all(s.get("ipa") for s in segments), "Isolated sound models require IPA or an educator-approved recording.")
    return provider, voices, lines


def ssml(profile, segments):
    root = ET.Element("speak", {"version": "1.0", "xmlns": NS, XML_LANG: segments[0]["locale"]})
    voice = ET.SubElement(root, "voice", {"name": profile["azure"]})
    for segment in segments:
        parent = voice
        if segment.get("style"):
            parent = ET.SubElement(voice, f"{{{MSTTS}}}express-as", {
                "style": segment["style"], "styledegree": str(segment.get("style_degree", 1))})
        lang = ET.SubElement(parent, "lang", {XML_LANG: segment["locale"]})
        attributes = {"rate": f"{segment.get('rate', 100)-100:+d}%"}
        for control in ("pitch", "volume"):
            if segment.get(control):
                attributes[control] = f"{segment[control]:+d}%"
        pace = ET.SubElement(lang, "prosody", attributes)
        if segment.get("ipa"):
            ET.SubElement(pace, "phoneme", {"alphabet": "ipa", "ph": segment["ipa"]}).text = segment["text"]
        else:
            pace.text = segment["text"]
        if segment.get("pause_ms"):
            ET.SubElement(voice, "break", {"time": f"{segment['pause_ms']}ms"})
    return ET.tostring(root, encoding="utf-8")


def render_azure(profile, segments, path):
    region, key = azure_login()
    request = Request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
                      data=ssml(profile, segments), headers={
                          "Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                          "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm", "User-Agent": "BAG-Voiceover/1"
                      }, method="POST")
    try:
        with urlopen(request, timeout=60) as response:
            data = response.read(30_000_001)
    except HTTPError as error:
        raise StudioError(f"Azure voice generation returned HTTP {error.code}. Check credentials, region and voice support.") from None
    except (URLError, TimeoutError):
        raise StudioError("Azure Speech could not be reached. Retry or explicitly select a local draft voice.") from None
    require(len(data) <= 30_000_000 and data[:4] == b"RIFF", "Speech service did not return a valid WAV.")
    path.write_bytes(data)


def normalize(source, destination, log):
    command([executable("ffmpeg"), "-y", "-v", "error", "-i", str(source),
             "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(destination)], log, timeout=60)


def render_local(profile, segments, path, work, log):
    say = shutil.which("say")
    require(bool(say), "Local voice rendering requires macOS say.")
    with wave.open(str(path), "wb") as combined:
        combined.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        for index, segment in enumerate(segments):
            text_path = work / f"segment-{index}.txt"
            text_path.write_text(segment["text"], encoding="utf-8")
            raw, wav = work / f"segment-{index}.aiff", work / f"segment-{index}.wav"
            command([say, "-v", profile["local"][segment["locale"]], "-r",
                     str(round(175 * segment.get("rate", 100) / 100)), "-o", str(raw), "-f", str(text_path)], log)
            normalize(raw, wav, log)
            speech_duration(wav)
            with wave.open(str(wav), "rb") as src:
                combined.writeframes(src.readframes(src.getnframes()))
            combined.writeframes(b"\0\0" * (segment.get("pause_ms", 0) * 24))


def script_digest(spec, root):
    recordings = [read_digest(local_file(root, line["recording"])) for line in spec["lines"] if line.get("recording")]
    return hashlib.sha256(json.dumps([spec, recordings], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def speech_duration(path):
    with wave.open(str(path), "rb") as audio:
        require(audio.getnframes() > 0 and audio.getframerate() == 24000 and audio.getnchannels() == 1
                and audio.getsampwidth() == 2, "Speech clip must be 24 kHz mono PCM.")
        return round(audio.getnframes() / audio.getframerate(), 4)


def speech_generate(root, spec, scratch, log):
    provider, profiles, lines = validated_lines(spec)
    folder = scratch / "voiceover"
    folder.mkdir()
    work = scratch / "speech-work"
    work.mkdir()
    manifest = {"version": 1, "provider": provider, "script_digest": script_digest(spec, root), "lines": []}
    outputs = []
    for line in lines:
        clip = folder / (line["id"] + ".wav")
        if line.get("recording"):
            normalize(local_file(root, line["recording"], {".wav", ".mp3", ".ogg", ".aiff", ".flac"}), clip, log)
            origin = "recorded"
        else:
            origin = provider
            if provider == "azure":
                render_azure(profiles[line["speaker"]], line["segments"], clip)
            else:
                render_local(profiles[line["speaker"]], line["segments"], clip, work, log)
        manifest["lines"].append({"id": line["id"], "text": line["text"], "role": line["role"],
                                  "speaker": line.get("speaker"), "direction": line.get("direction", ""),
                                  "file": clip.name, "origin": origin,
                                  "duration_seconds": speech_duration(clip), "sha256": read_digest(clip)})
        outputs.append(("voice_clip", clip.name, "audio", clip))
    manifest_path = record(folder, "voiceover-manifest.json", manifest)
    package = scratch / "Voiceover assets.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in folder.iterdir():
            archive.write(path, path.name)
    outputs.extend([("voice_manifest", "Voiceover manifest.json", "report", manifest_path),
                    ("voiceover_bundle", "Voiceover assets.zip", "asset", package)])
    return outputs, {"voiceover": manifest, "evidence": "Measured audio durations and file hashes. Listen and review pronunciation, casting and delivery before production."}


def verify_voiceover(source, entry):
    from .production import load_spec
    require(isinstance(entry, dict), "Voiceover plan must be an object.")
    spec = load_spec(source, entry.get("source"))
    provider, _, lines = validated_lines(spec)
    integration = entry.get("integration")
    require(isinstance(integration, str) and integration and not PurePosixPath(integration).is_absolute()
            and ".." not in PurePosixPath(integration).parts and "\\" not in integration,
            "Voiceover integration must be a relative game folder.")
    manifest = load_spec(source / "game", integration + "/voiceover-manifest.json")
    require(manifest.get("script_digest") == script_digest(spec, source), "Voiceover script changed. Regenerate and import the reviewed clips.")
    entries = manifest.get("lines", [])
    require(isinstance(entries, list) and len(entries) == len(lines), "Import every planned voiceover clip.")
    for line, item in zip(lines, entries):
        name = line["id"] + ".wav"
        require(isinstance(item, dict) and item.get("id") == line["id"] and item.get("file") == name,
                "Voiceover manifest does not match the script.")
        require(item.get("origin") == ("recorded" if line.get("recording") else provider) and item.get("origin") in {"azure", "recorded"}, "Local draft voices require replacement before audio approval.")
        path = local_file(source / "game", integration + "/" + name, {".wav"})
        require(item.get("sha256") == read_digest(path) and item.get("duration_seconds") == speech_duration(path),
                "Voiceover clip changed. Regenerate and import its matching manifest.")
    return manifest
