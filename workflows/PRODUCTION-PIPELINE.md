# Production pipeline for the AI

New projects use the web-production workflow. Existing web-2d and Godot reference projects retain their original workflow.

The developer supplies a GDD and the AI resolves important decisions before authoring the first browser playable. The runner creates an editable `source/production/pipeline.json` from [the template](pipeline-template.json). Fill it with the agreed direction, references, target devices, size and readiness budgets, design source, animation method and expected evidence. Tool choices and [reference-informed motion cases](ANIMATION-REVIEW.md#reference-informed-motion-rehearsal) are reviewed with the visual design. The capture stage runs independent real-input motion samples and publishes the visual criteria and evidence.

## Execution sequence

| Stage | Actual tool operation | Review |
| --- | --- | --- |
| Brief | Import the GDD-derived design and production decisions | Confirm scope and quality targets |
| Prototype | Package and launch the normal browser game in Chrome | First input, core fun, success, failure and retry |
| Visual development | Character review renders source sheets at intended playing size. Environment option validates and presents a design board | Original anatomy, character construction, expressions, key poses and visual identity |
| Art | Validate source archive and asset provenance | Consistent, editable original artwork and fit |
| Animation | Run the selected Rigby2D, native, Blender or Spine adapter, or submit custom non-character motion source. Run game-specific pose checks in Chrome | Contact, expressions, acting, transition and game integration |
| Audio | FFprobe reads the audio. FFmpeg measures its signal | Hear the intended mix and timing against actual game events |
| Capture | Chrome renders gameplay and character clips. FFmpeg produces 30-fps movies and contact sheets. Planned OpenToonz or Synfig scenes are rendered and checked against the game package | Review whole-game motion, camera, staging, input feel and sound in live play |
| Playtest | Independent Chrome routes send real input and make browser assertions | Review the observed results and the declared coverage |
| Release | Package and launch the reviewed build in Chrome. Check package size and local readiness budget | Release evidence and portable ZIP |

The release uses the same packaged files as the approved capture and independent playtest. The runner fingerprints the actual package inputs, rejects a changed game, and requires rerunning the relevant stage. The approved visual development and animation selection also have a fingerprint. The route specification is fingerprinted before release. Review decisions are attached to specific runs.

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
