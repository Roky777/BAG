# Game Studio Toolkit

A local production tool for original JavaScript web games. The AI uses the command line or MCP to work through a GDD. The browser control center shows the same live tasks, playable previews, character clips, test evidence, and revision history.

Give an AI with terminal access [the BAG repository](https://github.com/Roky777/BAG) and your GDD. Ask it to follow [AGENTS.md](AGENTS.md), prepare the workspace, and open your project in the control center. The agent runs the production tools and quality checks. You can play the latest work, decide whether it matches your brief, and request changes on the exact version.

From a checkout, `python3 scripts/start.py` prepares Pillow and the pinned Rigby2D dependencies, then starts the control center. Git, Python, and Node.js with npm are needed for the automatic setup. Browser tests use an installed Chrome or Chromium, and capture tools use FFmpeg. The **Tools** view reports which optional editors are available. Licensed editors require their own activation.

### Play & edit

The [professional animation workflow](workflows/PROFESSIONAL-ANIMATION.md) is the default for new character productions. It starts with a rough playable and real-input motion review before finished art and rigging. Later stages check registered source artwork, independent pose targets and motion in the game. Failed tests identify the affected layer, animation, anchor or frame for correction.

The workbench groups the original brief, art, gameplay scene and controls, rig placement, animation, audio, cinematic scenes, testing, release, and tool setup around one working preview. Each section shows its project tasks, current review evidence, relevant editable files, and available actions. The plan's authoring, scene, and browser route files can be downloaded, edited, or replaced here. Run the selected adapter directly from a supported specification, then use the stage review to approve or request changes.

Switch the working preview between **Desktop** and **Phone**, or use **Expand** to fill the workspace while keeping the game open. In sections with several files, use **Find a file** to filter by name or path. Press **Enter** to open the selected result or **Escape** to clear the filter. After saving, **Review checks** takes you to the affected verification stages.

Choose **Edit rest pose** in **Rig & placement**, or **Edit animation clips** in **Animation**, when the working game contains its planned Rigby2D character. Drag a joint or enter its X, Y, and rotation. Edit the rest pose for the base placement, or choose a clip, scrub to a time, and save a keyframe. BAG exports the edit through Rigby2D, saves it in the authoring specification, and updates the working game. Return to **Play & edit** to try the change and rerun checks. Use the source editor for topology, weight painting, and other structural changes.

Open **Play & edit** to try the current browser game. Use **Open file** to adjust simple JSON settings in a form, edit text or code, or replace an existing image or audio file with the same format. **Save & reload** shows the edited working build immediately. Reopen the file to undo the last dashboard edit while it still matches that revision. Each change is recorded in project activity and reopens the affected quality stages. During edits the tested package stays available separately in **Assets & Builds**. In projects with a build step, carry working `dist` edits back to their source before rebuilding.

## Open the control center

Requires Python 3.11+, Node.js 22+, Chrome or Chromium, and FFmpeg with ffprobe. A browser game can be plain JavaScript, Canvas 2D, or a framework compiled into static files. Set `CHROME_BIN` to select an installed Chrome or Chromium binary.

```sh
python3 studioctl.py doctor
python3 studioctl.py serve --port 8790
```

Open [the local dashboard](http://127.0.0.1:8790). If the port is occupied, use another port such as 8791. Choose **Skyline Relay · Web** and **Play latest build**, or use **New project** to start with a GDD. To seed the example in a clean checkout, run `python3 examples/load_web_example.py --prepare`. The starter decisions in that sample are labelled as the reference author's decisions.

The example supports Space or the Grip touch button. Hold to jump and catch, release to spring. Use A/D, arrow keys, or the touch arrows to steer. Use R or the retry button to begin again.

## Give a GDD to the AI

Ask the AI to start the project, clarify the major decisions, and bring back a first playable. The [browser quality playbook](workflows/WEB-QUALITY.md) tells it what to research, what to test, and what it should show at each iteration. The [agent skill](skills/game-development/SKILL.md) is available as a tool-use guide.

```text
command: python3
args: ["/absolute/path/to/game-development-toolkit/studioctl.py", "mcp"]
```

```sh
python3 studioctl.py new my-game --title "My Game" --gdd /path/to/GDD.md
python3 studioctl.py next my-game
python3 studioctl.py submit my-game brief brief /path/to/agreed-brief.md
python3 studioctl.py run my-game brief
```

New projects use the [production pipeline](workflows/PRODUCTION-PIPELINE.md) and its editable tool-selection plan. Design approval, selected animation tooling, audio and capture reviews, independent input routes and same-build package validation are part of the workflow. The runner returns the game directory. Build a portable static entry there, make the art and animation handoffs, and connect the game’s inspection routes as described in the playbook. The developer reviews real builds and specific captures. Approved versions remain available during revisions.

Projects, logs, revisions, and artifacts are in `.studio/` by default. Use `--home /path/to/workspace` before the subcommand to choose another location. The browser preview runs on a separate loopback origin, and the release task produces a ZIP for static hosting. Existing Godot projects can still be reopened through their original workflow. [Legacy Godot integration](workflows/GODOT.md)

## Free animation tools

Install the pinned Rigby2D CLI, AutoRig, AI MCP server and browser runtime dependencies with `python3 scripts/setup_rigby.py`. Blender LTS is the free 3D/2.5D authoring option. See [free animation toolchain](workflows/FREE-ANIMATION-TOOLS.md) for actual rigging, editable source, authored animation, and live-game export.

## 2D cinematics

Render editable OpenToonz and Synfig scenes with the [cinematic workflow](workflows/CINEMATICS.md).

## Character visual development

[Pip design exercise](examples/character-development/README.md) includes an original model sheet, six key action drawings and a structured character plan. The character review operation records the art and renders it at target game size before rigging. The Skyline Relay native rig is a technical demonstration of weighted meshes.

## Animation research and iteration

[300 Poki and CrazyGames studies](research/POKI-CRAZYGAMES-300-ANIMATION-STUDY.md), [50 earlier Poki game studies](research/POKI-50-ANIMATION-STUDY.md) and [animation production and review](workflows/ANIMATION-REVIEW.md) provide reference selection, motion authoring guidance and review criteria. Capture tasks create clips and half-second contact sheets.

## Production tool integration roadmap

[Production tools research and integration specification](research/PRODUCTION-TOOL-RESEARCH.md) records verified vendor capabilities, current implementation gaps, animation authoring contracts and the staged benchmark plan. The reusable native rig and browser route tools are implemented. See [production tool usage](workflows/PRODUCTION-TOOLS.md) for supported operations, specifications, and editor integration limits.

### Spoken games

Use [Voiceover production](workflows/VOICEOVER.md) for bilingual dialogue, reading models, recorded phonemes and script-driven WAV exports. Generate from the CLI, MCP or Audio workbench, then review and import the speech bundle.
