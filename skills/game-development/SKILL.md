---
name: game-development
description: Use the Game Studio Toolkit to turn a GDD into an original playable JavaScript web game, run browser and animation checks, collect versioned feedback, and package the result for web hosting. Use when a developer supplies this toolkit or asks to work on a project it manages.
---

# Game development

Use the existing project state through the toolkit's MCP tools or `studioctl.py`. New projects use the [production pipeline](../../workflows/PRODUCTION-PIPELINE.md). Fill the generated production/pipeline.json, use check_tools, and choose the authoring method that fits the agreed GDD. The workflow runs the selected adapter, records actual evidence and requires stage review. The AI must bring the real artifacts to the developer and apply feedback before advancing.

1. Read the GDD and ask about decisions that change the core loop, game feel, art direction, and target devices. Make the first playable scope observable. Follow the [game interface workflow](../../workflows/GAME-INTERFACE-REVIEW.md) for loading, opening, HUD, menus and recovery. Review the original screen composition alongside the gameplay prototype.
2. Follow `next_task` and use the supplied artifact roles. Keep authored files editable. Use ImageGen or other tools exposed by the host for original art where useful. After approving playable blocking, establish the character design with construction, silhouette, model sheets, expression studies and action key drawings. Use character_review for actual gameplay-scale comparisons. Build separated layers, weighted deformation, expressions and grounded contact for a hero character.
3. Before finished character art or a production rig, run the [playable blocking review](../../workflows/PRODUCTION-PIPELINE.md#playable-blocking). Fix issues at the stage responsible and redo the timed review until the action reads in play. Open and play the normal browser entry. Evaluate first input, replay, visible feedback, and flow at the intended camera instead of judging source or isolated images. Follow the [browser workflow and quality playbook](../../workflows/WEB-QUALITY.md) for evidence and the JavaScript inspection contract.
4. Use [the animation production review](../../workflows/ANIMATION-REVIEW.md) and its 300-game reference study. Bring the developer a playable build, the same action at gameplay scale and in close-up, generated contact sheets, timed motion rehearsal samples from real input, and evidence from success and failure. Record their decision on the exact version. When feedback calls for a change, fix the specific issue and recapture the same route. Keep previous builds available.
5. Package portable web files after the agreed creative and functional reviews. Label automated paths, local verification, and physical devices still to test. Public publication needs the developer’s direction.

Use the [production tool instructions](../../workflows/PRODUCTION-TOOLS.md) for actual weighted character rig export, browser motion rendering and independent input routes. Use [Rigby2D](../../workflows/FREE-ANIMATION-TOOLS.md) for real-time 2D characters with editable rigs, IK and actual animation curves. Use Blender for 3D or 2.5D. Pose sheets are art-direction references only. Run the actual selected editor, review the exported live runtime, and preserve the original rig.

See the [toolkit README](../../README.md) for launch and agent connection instructions.

For cutscenes, use the [OpenToonz and Synfig cinematic workflow](../../workflows/CINEMATICS.md) and review the editable source and packaged video.

For all new character productions, follow the [professional animation workflow](../../workflows/PROFESSIONAL-ANIMATION.md). Run registered master checks, author and test meaningful motion cases, inspect the playable and correct defects before user review.

For narrative and reading games, follow [voiceover production](../../workflows/VOICEOVER.md). Generate and audition speech assets, use explicit language and pronunciation cues, and verify the reviewed manifest in the audio stage.
