# Browser game production tools

The [default production pipeline](PRODUCTION-PIPELINE.md) executes the selected tools during their workflow stages. The operations are also exposed individually through the terminal and MCP. Tool runs save evidence in the dashboard project history and artifact library. A successful tool execution records technical validation. The developer can still request changes to the visual result.

## Character pipeline

1. Write the character role, personality, silhouette, construction, proportions, costume, acting and action list. Draw exploratory thumbnails and construction studies before committing to the final shape. Create a consistent turnaround and expression sheet, then draw the important action poses. Use the character review tool and bring the rendered art and gameplay-scale evidence to the developer for design review before rigging.
2. Generate or draw original art in consistent views. Separate head, eyes, mouth, torso, limbs, clothing and accessories where motion requires it. Preserve overlap around joints. Retain editable source and provenance.
3. Author a project-relative rig JSON using the schema in the sample. Run the rig builder, review the alpha and deformation, then render clips. Iterate the art and mesh together.
4. Integrate the exported runtime or adopt a compatible animation framework. Connect animation states to actual input, collisions, sounds, camera movement and effects. Use animation events for synchronized impact moments.
5. Review gameplay in the packaged game. Compare motion at playing size and slow motion. Inspect anticipation, recognition of expression, contact, follow-through, control response, transitions and recovery. Review sound separately in live gameplay.
6. Repeat external browser routes after changes. Ask the developer to judge actual gameplay and approve a specific build.

## Character visual development

The character_review operation checks a planned design and actual art rather than generating a rig. It verifies the model sheet, transparent key pose sheet, named source rectangles and contact anchors, then renders a close-up and intended game-scale review in Chrome. It saves the original sheets, preview PNG, report and editable plan ZIP. A valid report still needs artistic review. See [Pip's design exercise](../examples/character-development/README.md) for an example, with a model sheet, six action drawings and their source specification. Canvas source rectangles preserve the original artwork.

In production, choose a drawing workflow per animation. Hand-drawn key poses and in-betweens help with substantial silhouette changes, foreshortening, complex expressions and impact smears. A skeletal rig is suitable for reusable idle, gaze, limb positioning and many transitions. For polished cutout animation retain separate eyes, lids, eyebrows, mouth shapes, hands, clothing and overlapping parts in artist-editable source. Review against the approved character sheet and motion brief, especially at normal play speed.

```sh
python3 studioctl.py produce skyline-relay-web character_review character-development/character-plan.json
```

Copy examples/character-development into the project source directory first. The tool needs Pillow, Node and Chrome.

## Native web rig

Requires Python Pillow, Node, Chrome and FFmpeg (rendering). From the toolkit directory:

```sh
python3 studioctl.py produce skyline-relay-web build_rig production/courier-rig.json
python3 studioctl.py produce skyline-relay-web render_rig production/courier-rig.json
python3 studioctl.py produce skyline-relay-web browser_route production/browser-route.json
```

Copy the sample specifications from examples/web-game/production into the project's source/production directory if needed. Texture paths are relative to project source. The runtime ZIP contains browser-ready images, a preview, and a reusable module.

Rig version 1 uses parent-first bone records (name, parent, position, optional rotation). Positions are pixels with positive Y down and rotations are radians. Attachment vertices contain bind-world position, normalized UV, and one to four positive bone weights summing to one. Triangles are indices of three vertices. Order attachments back to front. Painted PNG or WebP assets require RGBA and transparent pixels; opaque_mesh may be explicitly true for a mesh texture. Animation tracks contain absolute local position and rotation keys as [time,value] pairs, with time in seconds. Clips can contain named timed events. See examples/web-game/production/courier-rig.json.

Runtime functions: loadRig(url), rig.pose(clip,time), rig.draw(context,pose), rig.events(clip,from,to). A game's animation controller owns transitions, easing and sound synchronization. The current runtime uses linear key interpolation and weighted deformation. IK, mesh editing UI, automatic masking, facial morph targets, advanced curves and state blending still require additional authoring tools or code.

## External browser test

A route is a JSON object with a steps array. Available actions are wait (ms), key_down/key_up (key and code), click (selector), assert_text (selector and exact text), assert_visible (selector and optional visible boolean), screenshot. Routes must have at least one assertion. Input travels through Chrome DevTools Protocol and does not depend on an inspection interface embedded in the game. Assertions inspect DOM state, so canvas games should expose meaningful accessible state. Recorded evidence includes screenshots and observed/expected results. Add routes for onboarding, a successful challenge, a miss, retry, pause/resume and persistence where applicable.

## Editor integrations

Rigby2D: default free real-time character editor. The rigby_author tool generates an editable .rigby project from PSD AutoRig, a native rig JSON or an existing skeleton, runs the editor CLI for animation curves/constraints, exports reusable part textures and skeletal motion, and checks the real WebGL playback. See [free animation tools](FREE-ANIMATION-TOOLS.md).

Blender authoring: blender_author accepts a native rig specification or {"rig":"production/character-rig.json"}. It creates an editable .blend with packed textures, weighted armature, named actions and keyframe curves, then renders a real Blender still and tests GLB playback in Chrome via Three.js.

Blender: supply JSON with source pointing to an existing .blend file; operation blender_export produces GLB using background Blender. Set BLENDER_BIN if needed. Character authoring and animation must occur in the source project. Use blender_author for new rig projects.

Spine: supply JSON with source pointing to an existing .spine or Spine-compatible skeleton JSON; operation spine_export requests import (if JSON) and json+pack export. Set SPINE_BIN to the licensed editor executable. Check runtime license and target compatibility. Both editor adapters require an installed application and successful local export before claiming readiness.

Harmony: application detection only. Plan a licensed editor integration for cutout animation and cinematics if needed. No automated Harmony authoring or export is implemented.

## AI client

Call production_tool with project, operation and specification. The operation is character_review, rigby_author, blender_author, build_rig, render_rig, browser_route, blender_export or spine_export. Use check_tools to learn installed capabilities, artifact_path to open evidence and project_status to inspect results. Do not interpret the tool's numerical checks as creative approval.
