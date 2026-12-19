# Production tools for AI-authored web games

Research date: 19 December 2026. This is an integration specification for Game Studio Toolkit. It builds on the [50-game Poki animation study](POKI-50-ANIMATION-STUDY.md) and targets original browser games with production-quality game feel, art, animation and sound. Commercial revenue and creative success depend on the game and audience. None of the proposed integrations has yet demonstrated that outcome.

## Evidence and current capability

The public GameDevBench paper reports 333 game-development tasks and a best result of 53.8%. The paper also reports that visual feedback raised GPT-5.4's success from 41.1% to 52.0% under its evaluation settings. These results motivate a workflow that gathers rendered visual evidence and repairs defects. They are task-level results, and do not measure the quality of full commercial games. [Published paper](https://proceedings.mlr.press/v306/chi26a.html)

Our current repository contains a persistent runner, MCP interface, browser dashboard, web packaging, Chrome screenshot/capture adapter, FFmpeg media checks, an ImageGen asset handoff, and a small JavaScript example. The original example uses a custom textured arm mesh. Its geometry assertions are authored in the game. Browser checks call its inspection API. They are useful regression evidence, but can miss visual defects and cannot independently determine fun or artistic quality.

The 50 Poki previews provided motion and composition references. They are edited excerpts, not full footage of all games or evidence of which tools produced them. The local machine contains Krita, Chrome and Godot; the application-directory check did not find Blender, Spine Professional or Harmony. Their installation, licensing, and adapter tests are pending.

## Tool registry and integration priority

Priority refers to implementation order. A candidate documented by a vendor still needs a working local adapter and a validated output before we advertise it as supported.

| Tool | Job and AI operation | Output and verification | Priority / status |
|---|---|---|---|
| ImageGen | Generate original designs, environments, props, character part sheets via the host's image tool. | Retain prompt, selected art, alpha and provenance; inspect consistency and fit. | P0, working host handoff |
| Pillow / ImageMagick | Deterministic asset cropping, channel and dimension checks, resizing, atlas preprocessing. | RGBA parts with pivot metadata; reconstruct the neutral character and compare with approved design. | P0, Pillow working; ImageMagick candidate |
| Krita | Editable original painting, layered corrections and frame-by-frame drawing; use editor for work needing judgment. | Layered source and PNG sequences; inspect overlays, silhouette and animation timing. [Animation manual](https://docs.krita.org/en/user_manual/animation.html) | P0, installed, production adapter pending |
| Spine Professional | AI writes structured skeleton, mesh and animation data, opens/imports through the licensed editor, refines weights/keyframes; CLI exports data and packs textures. | Editable project, matching runtime JSON/binary and atlas; compare actual web playback to source poses. [CLI](https://esotericsoftware.com/spine-command-line-interface) [Pixi runtime](https://esotericsoftware.com/spine-pixi) | P0, proposed; paid license required |
| Blender | Python via bpy and background execution for geometry, armatures, IK, weights, shape keys, materials, lighting, and keyframed animation. | .blend sources, rendered PNG sequences or GLB, pose checks and visual renders. [Python quickstart](https://docs.blender.org/api/current/info_quickstart.html) [CLI render](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html) [glTF](https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html) | P0, proposed |
| Toon Boom Harmony | Script existing scene operations in JavaScript batch mode; author custom drawings, facial substitutions and cutout performance in editor, export sprite sequences or atlas. | .xstage source, atlas/data or frame sequence. Verify importer and expressions. [Scripting](https://docs.toonboom.com/help/harmony-24/scripting/script/index.html) [Game pipeline](https://docs.toonboom.com/help/harmony-24/premium/gaming/about-gaming-book.html) | P1, proposed; paid tool |
| Aseprite | Pixel-art animation, named action tags, sprite atlas export from approved source. | Editable source, tagged frame durations and PNG/JSON atlas. [CLI](https://aseprite.org/docs/cli/) | P1, proposed |
| PixiJS | Render textured characters, meshes, sprite sequences, effects and composited backgrounds; connect to original gameplay code. | Local browser runtime, deterministic pose playback and screen capture. [Docs](https://pixijs.com/8.x/guides/components/filters) | P0, proposed |
| Phaser | Use JavaScript game scenes, input, cameras, tilemaps, lightweight arcade or Matter physics. | Browser build with representative gameplay, controller mapping, collision debug and retry. [Physics](https://docs.phaser.io/phaser/concepts/physics) [Scenes](https://docs.phaser.io/phaser/concepts/scenes) | P0, proposed |
| Matter.js | Rigid bodies, constraints and contact for physics-based 2D games where appropriate. | Test rope/constraint behavior, collision filtering and reproducibility. [Constraints](https://brm.io/matter-js/docs/classes/Constraint.html) | P0, proposed |
| Three.js / PlayCanvas | JavaScript 3D game path, materials, scene graph, animation and cameras. Pick engine for GDD. | Lighting preview, GLB character playback, profiling. [Three.js game guide](https://threejs.org/manual/pages/game.html) [PlayCanvas](https://developer.playcanvas.com/user-manual/engine/) | P1, proposed |
| Rapier | JS/WASM physics for 3D or 2D when appropriate, colliders and constraints. | Collision debug, contact and fixed-step simulation checks. [JS colliders](https://www.rapier.rs/docs/user_guides/javascript/colliders/) | P1, proposed |
| Tiled / LDtk | Editable level maps and entities. Generate map JSON, open in editor, preserve IDs and collision layers. | Level sources and validated import; check spawn, reachable goal, bounds, checkpoints. [Tiled JSON](https://doc.mapeditor.org/en/stable/reference/json-map-format/) [LDtk JSON](https://ldtk.io/docs/game-dev/json-overview/) | P0, proposed |
| Web Audio / Howler.js | Audio bus, sound sprites, first-input unlock, volume control, event-synchronized effects and music transitions. | Cue sheet, sample files, audio event log and actual playback recordings. [Web Audio](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Using_Web_Audio_API) [Howler](https://github.com/goldfire/howler.js) | P0, proposed |
| REAPER | Optional audio production/mixing scripts via ReaScript, stems and edited cues from approved sources. | Editable session and rendered stems. Check clipping, loops, mix in game. [API](https://www.reaper.fm/sdk/reascript/reascripthelp) | P1, proposed |
| FFmpeg / FFprobe | Transcode audio and video, produce visual evidence, inspect stream and volume. | 30 fps clips, contact sheets, audio metadata; review audio in game. | P0, working |
| glTF Validator / glTF Transform / KTX2 | Validate asset structure and optimize 3D assets and textures for download and memory. | Validation JSON and size/performance comparison. [Validator](https://github.com/KhronosGroup/glTF-Validator) [Khronos asset optimization guidance](https://github.com/KhronosGroup/3D-Formats-Guidelines/blob/main/subpages/KTXArtistGuide_glTF-Transform.md) | P1, proposed |
| Chrome DevTools Protocol | Current screenshot/capture and inspection adapter; add actual keyboard/mouse/touch events, frame measurements and console/network inspection. | Browser evidence and reproducible routes independent of game-reported pass flags. | P0, partially working |
| Playwright | Run browser automation with traces, snapshots, input, multiple viewport targets and browser projects. | Reproducible launch/failure/retry/save traces using actual browser input. [Trace viewer](https://playwright.dev/docs/trace-viewer-intro) | P0, proposed |
| Game Studio runner, SQLite, MCP | Task scheduling, tool availability, versioned deliverables and human feedback. | State, artifacts, retries and review decisions; verify resume and invalidation. | P0, working |

Spine licensing constrains how a publicly distributed generic toolkit can bundle a runtime. The initial approach is a local adapter using the developer's own properly licensed editor, with a separately licensed runtime in the game when appropriate. Validate applicable terms before bundling. [Vendor licensing](https://esotericsoftware.com/spine-purchase) [Runtime integration clarification](https://esotericsoftware.com/forum/d/30895-licensing-clarification-for-an-open-source-spine-mcp-integration-rydspine-mcp)

## Production pipeline and usable tool contracts

1. **Intake and design** — GDD, major decisions, player journey and quality references. Select a runtime and animation approach appropriate to the game. Define observable mechanics, target hardware, first-play scene, controls, and animation inventory. Store approved decisions.
2. **Prototype** — Implement and test the full challenge/retry loop with simple visuals. Play normal controls. Show an actual browser build and capture; review gameplay before multiplying content.
3. **Visual production** — Generate and refine a model sheet and source layers. Validate alpha, pivots, overlaps and proportions; show actual assembled neutral pose on the game camera before rigging. Keep editable sources and provenance.
4. **Rig and animation** — Author skeletal topology and constraints, skin weight ranges, facial controls, hand/foot contacts and clip timing in the appropriate package. Make idle, anticipation, action, contact, secondary motion, recovery and interruption clips. Render a fixed pose stress suite and playback. Record failures with exact frame names.
5. **Runtime assembly** — Import the validated assets and use named game events to blend and trigger animations. Physical world positions drive hand targets, feet and prop anchors. Add camera, lighting, particles, and audio with coherent event timing. Ensure input remains responsive during animation transitions.
6. **Level and content production** — Use an editable map/scene representation where appropriate. Build early-to-late difficulty, checkpoints, visual readability and pacing. Use data and validators for repeated content, then play representative paths.
7. **Quality and optimization** — Compare before/after captures in identical routes and camera. Use screen-size checks, actual browser input, fixed-step simulation, cold-cache network measurements, frame-time distributions and device-specific budgets. Test touch and keyboard, focus loss, interruption, sound on/off, and save/reload. Inspect exported outputs.
8. **Release** — Build portable static web package, verify exact release on target browsers and representative devices, retain source assets, credits and licensing information. Test Poki SDK integration if the developer is targeting Poki. Keep publisher and release authorization separate.

Every adapter needs capability detection, a versioned documented tool interface, fixed allowed outputs, structured errors, source paths, test evidence and re-runnable examples. Suggested callable contracts for the next implementation:

- `build_character_rig(source_layers, rig_spec)` → editable rig and deformation report.
- `author_animation(rig, action_spec, constraints)` → named clips and timelines with contact/release events.
- `render_pose_suite(rig, pose_set)` → neutral/motion/face/attachment renders and contact metrics.
- `export_animation(rig, runtime_target)` → atlas, metadata and version manifest.
- `compile_level(level_source, target)` → runtime map and validation failures.
- `run_browser_route(build, input_script, viewport)` → browser trace, rendered frames, input results and timing.
- `compare_motion(previous, revision, route)` → aligned contact sheets and measured differences for review.

These are proposed interfaces; the current runner does not expose them yet. Prefer a native CLI or documented API. Where an editor action cannot be scripted reliably, return a specific handoff for the host AI or animator. Preserve the real outputs when restarting or replacing a failed job.

## Example implementation recipes

### Blender — a controllable authoring pipeline

Create a local version-pinned Blender adapter which runs a project-owned Python script with `blender --background --python script.py` (or opens an existing .blend first). The script may create geometry, bind armature and mesh, keyframe pose bones, and export GLB. Write a neutral, stretch, bent-joint, contact and recovery pose test. Capture normal-speed animation with fixed lighting and inspect it in the target browser. Make sure source files, generated outputs and script are in the project.

### Spine — import, review, export

Create a version-aware structured skeleton/mesh/clip generator, inspect data against the supported version's format, import it through the licensed editor (documented `-i skeleton.json -o character.spine -r`). Export through the editor/CLI using a saved export preset or `-e json+pack` when suitable. Check skeleton and atlas compatibility with the selected runtime. Verify both close-up and actual camera size. The import/export CLI itself does not provide full auto-rigging or creative animation. Validate the authored data and editor workflow on a real test character.

### Harmony — bespoke cartoon acting

Use source artwork, expression drawings and an authored scene. Script batch operations where supported using the vendor's scene/compile invocation, and export PNG frames or sprite data to the game's atlas importer. Review timing and compositing at actual camera size. Keep Harmony scene source so notes can be acted upon. This path requires an installed licensed editor.

### Audio and art delivery

For paid external creation tools or missing capabilities, provide a usable asset request with scene timing, input event, duration, stems or layers, source format, output spec, references, usage and acceptance. Import assets by the same runner contract. For music, check beat alignment, loop seams and mix during actual play. For voice, record phoneme or timing cues for lip sync and check actual delivery. No existing API integration is assumed for external generators.

## Objective evaluation and creative evaluation

Poki's platform guidance prioritizes load speed, mobile compatibility, clear first-time access, and player fit. [What Poki looks for](https://developers.poki.com/guide/what-we-look-for) [Web Fit](https://developers.poki.com/guide/web-fit-test) [Player Fit](https://developers.poki.com/guide/player-fit-test)

Use objective checks for time to first playable frame, bytes loaded, frame-time percentile, errors, input-to-visible response, save/reload, clipping, and anchor displacement. Choose budgets for the GDD and named device. Use independent player sessions for onboarding, comprehension, enjoyment, replay and animation quality. Compare motion with references for similar mechanics, preserving original visuals and level design. See [Poki 50-game motion study](POKI-50-ANIMATION-STUDY.md).

## First integration order

1. Blender and Spine capability detection, a minimal real rig/clip authoring job and local import/export validation. Add editor-specific guides and prove a legal runtime path; use Blender-generated sprite frames as an available route if Spine is unlicensed.
2. Animated original hero demonstration. Require editable rig, a stress-test pose set, independent facial controls and complete contact, release and recovery clips. Play the imported animation via the intended JS runtime, not merely source rendered artwork.
3. Add browser-driven test inputs, frame-time measurements, comparison captures and review of actual animation. Track limitations of headless/browser simulation and human testing independently.
4. Add one reusable 2D scene template, level map import, physics constraints and audio event management. Build a small original game with the same rubric applied to the Poki references.
5. Compare against a normal AI using identical model, GDD, tools access, time budget and independent scoring. Use at least a character action game and a different genre; retain all failures and record reviewer ratings. The toolkit's advantage is established only after measured improvement. Expand to 3D and cinematic pipelines against real GDDs.
