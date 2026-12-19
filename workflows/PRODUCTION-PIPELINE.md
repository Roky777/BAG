# Production pipeline for the AI

New projects use the web-production workflow. Existing web-2d and Godot reference projects retain their original workflow.

The developer supplies a GDD and the AI resolves important decisions before authoring the first browser playable. The runner creates an editable `source/production/pipeline.json` from [the template](pipeline-template.json). Fill it with the agreed direction, references, target devices, size and readiness budgets, design source, animation method and expected evidence. Tool choices and [reference-informed motion cases](ANIMATION-REVIEW.md#reference-informed-motion-rehearsal) are reviewed with the visual design. The capture stage runs independent real-input motion samples and publishes the visual criteria and evidence.

## Execution sequence

| Stage | Actual tool operation | Review |
| --- | --- | --- |
| Brief | Import the GDD-derived design and production decisions | Confirm scope and quality targets |
| Prototype | Package the rough game and drive its hardest action through the normal Chrome entry | Judge the action at its intended camera and approve timed observations before producing character art |
| Visual development | Character review renders source sheets at intended playing size. Environment option validates and presents a design board | Original anatomy, character construction, expressions, key poses and visual identity |
| Art | Validate source archive and asset provenance | Consistent, editable original artwork and fit |
| Animation | Run the selected Rigby2D, native, Blender or Spine adapter, or submit custom non-character motion source. Run game-specific pose checks in Chrome | Contact, expressions, acting, transition and game integration |
| Audio | FFprobe reads the audio. FFmpeg measures its signal | Hear the intended mix and timing against actual game events |
| Capture | Chrome renders gameplay and character clips. FFmpeg produces 30-fps movies and contact sheets. Planned OpenToonz or Synfig scenes are rendered and checked against the game package | Review whole-game motion, camera, staging, input feel and sound in live play |
| Playtest | Independent Chrome routes send real input and make browser assertions | Review the observed results and the declared coverage |
| Release | Package and launch the reviewed build in Chrome. Check package size and local readiness budget | Release evidence and portable ZIP |

The release uses the same packaged files as the approved capture and independent playtest. The runner fingerprints the actual package inputs, rejects a changed game, and requires rerunning the relevant stage. The approved visual development and animation selection also have a fingerprint. The route specification is fingerprinted before release. Review decisions are attached to specific runs.

## Playable blocking

The default version 2 character plan creates `production/blocking.json`. Name one difficult action with `action`, describe what should read and feel with `intent`, describe distance, framing and motion with `camera`, and supply a project-relative `route`. Existing version 1 character projects can opt in by adding `"blocking": "production/blocking.json"` to the pipeline plan. Environment projects keep the browser preview.

1. Block one complete challenge through the normal browser entry in `source/game`. Draw rough silhouettes and key poses, then tune rhythm, contact, camera and player control there. Choose the motion most likely to expose a problem. Include the lead-in, physical action, recovery into control, and a way to retry.
2. Author a short real-input route at the intended test viewport. Trigger the action by keyboard or pointer, sample it with `motion_samples` whose `case` equals `action`, and assert an observable outcome. Keep the recorded route under 20 seconds. A climb might use the following route. The selector and key must correspond to the game's real controls and feedback.

   ```json
   {
     "viewport": {"width": 960, "height": 540},
     "steps": [
       {"action": "key_down", "key": "ArrowUp"},
       {"action": "motion_samples", "case": "climb", "count": 8, "interval_ms": 100},
       {"action": "key_up", "key": "ArrowUp"},
       {"action": "assert_text", "selector": "#status", "text": "On ledge", "timeout_ms": 1000}
     ]
   }
   ```

3. Run `prototype`. Play the saved ZIP and inspect the normal-speed clip and sampled poses. The silent MP4 preserves actual Chrome frame timing on a 30 fps timeline. Review silhouette, weight, timing, transition, acting and responsiveness against the brief. Copy the run's assessment template to `source/production/blocking-assessment.json`. For each criterion, enter an observation grounded in the clip, its timestamp in seconds, and `pass` or `revise`.
4. Fix motion at its source. Record a structured revision with `diagnosis.area` set to `pose`, `timing`, `art`, `rig`, `integration` or `camera`, and write the intended correction in `diagnosis.fix`. Request changes, repair the cause, and rerun the same route. The dashboard also accepts direct developer feedback.
5. Approve only after replaying the action with normal input. Approval pins the reviewed assessment, playable and route. Carry the accepted poses, timing and camera into design and rigging. The game can evolve after approval. Changing the blocking specification or route requires a fresh approved run. Later capture and release checks still apply to the finished build.

Use the [game interface workflow](GAME-INTERFACE-REVIEW.md) to review loading, opening, gameplay layout, menus and outcomes through the same project stages.

## Choose the tools suited to the GDD

- Character illustration: use ImageGen or an external artist's editable drawing workflow. Preserve the actual source sheets, variants and prompts or other provenance. The tool verifies and presents the source artwork, but actual visual quality is reviewed by a person.
- Real-time 2D characters: use `rigby`, the default free editor integration. See [Free animation tools](FREE-ANIMATION-TOOLS.md). Use layered PSD artwork, AutoRig, editable .rigby files, authored keyframes, IK, weighted meshes and the live WebGL runtime.
- Native 2D skeletal characters: use `native_rig`. The animation source is the weighted rig JSON, and the stage runs native rig generation and browser rendering. Use the generated runtime or integrate a verified alternative implementation into the game.
- Blender characters: use `blender` with an existing authored .blend and export specification. This needs an installed Blender. The current adapter exports, and does not automate authoring in Blender.
- Spine: use `spine` with an existing Spine project or compatible skeleton JSON. A licensed editor and compatible runtime are required. The adapter requests export and the game must integrate and animate the resulting skeleton.
- Character drawings and expression studies guide the rig. The production workflow requires a real editable rig for playable characters.
- Custom procedural motion: use `custom` with source evidence and named checks relevant to the motion, e.g. squash/stretch, contact or recovery. This suits physics and abstract objects.
- Harmony: optional licensed cinematic authoring. Its JavaScript game-runtime adapter is still pending.

A project uses the tools relevant to its art and runtime. The AI should check actual availability rather than claiming use of an unavailable editor. When an external tool is required, supply a clear handoff and bring its resulting artifacts into the project before approving the stage.

## Pipeline plan

All paths in the plan are project-source-relative. The design stage requires the actual design source. Planned animation and route files can be authored later. For a character design use a character review JSON. For an environment-only game use a rendered PNG, WebP or JPEG board.

Use the native, Blender or Spine specification formats in [production tools](PRODUCTION-TOOLS.md). For non-character procedural motion, provide editable source evidence. Every game must expose meaningful named checks through its browser inspection contract. The plan names at least two animation checks. For a skeletal character, set animation.integration to its packaged game directory. The animation stage compares the exported skeleton/texture data or GLB to the actual files in the browser game. Run the auxiliary adapter first, import its output, then review the in-game result.

Independent routes declare launch, core_action, success, failure and retry coverage. Persistence is required when the game saves progress. Use `reload` and `assert_storage` or a saved-state UI assertion to test it. Routes can have an optional viewport with width, height and mobile, and assertions can specify timeout_ms for asynchronous results. Canvas games can use coordinate-based click, pointer_down and pointer_up in addition to keyboard input. The route report preserves observed values, expected values and screenshots. Coverage labels alone are insufficient to prove the gameplay path, so review actual steps and evidence.

Budgets refer to uncompressed bytes in the release package and observed readiness time in local Chrome. They are local smoke checks. Real hardware, frame pacing, network, accessibility and product quality need additional testing. Review failures and improve the affected output, then rerun the same tool and route. Do not substitute a self-reported simulation for the independent input route.

For projects with cutscenes, see the [OpenToonz and Synfig workflow](CINEMATICS.md).
