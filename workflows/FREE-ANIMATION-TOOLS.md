# Free animation toolchain

The default 2D character pipeline uses Rigby2D. It is a free, MIT/Apache-2.0 licensed skeletal animation editor, command-line tool, AI MCP server and web runtime. Blender is the free alternative for 3D and 2.5D characters, effects, cinematics and editable geometry.

## Verified local installation

- Rigby2D v0.6.2, verified Git commit `5ff59363a6d85ee125d3dd7f94b84fcc2280ad45`. The CLI and MCP server run. The installed server exposes 61 tools. [Official CLI](https://rigby2d.com/docs/cli.html) · [MCP documentation](https://rigby2d.com/docs/mcp.html)
- Blender 4.5.17 LTS for macOS ARM64. Installed from its official DMG after checking the release SHA-256. [Blender LTS](https://www.blender.org/releases/4-5/)
- Three.js is pinned in package-lock.json and used for browser glTF animation playback. [Animation system](https://threejs.org/manual/pages/animation-system.html)

For another checkout, install Blender from its official distribution and run:

```sh
python3 scripts/setup_rigby.py
python3 studioctl.py doctor
```

The setup downloads Rigby2D's small CLI/core source checkout and runs npm ci. The PSD reader, sandboxed Python support and Three.js are pinned dependencies. Your local editor and dependencies remain outside Git. Use RIGBY2D_ROOT or BLENDER_BIN to select an existing installation.

## Real-time 2D character pipeline

1. Use the GDD and approved design sheet to establish anatomy, costume, expressions, characteristic poses and visual identity.
2. Draw the actual character as aligned and named editable layers in Krita/PSD. Overlap neighbouring joints. Separate near and far limbs, eyes, pupils, lids, brows, mouth, torso, head, tail and clothing. Retain the PSD and original artwork. No animation-frame sprite sheets.
3. Use Rigby2D AutoRig to generate bones, meshes, weights and IK. Review identified parts, correct role and side errors, and clean up mesh topology and weights before animation. Retain the resulting .rigby work file.
4. Author animation curves and events on the actual rig. Set hand and foot targets, anticipation and contact timing, brows, eyes and mouth shapes, secondary cloth and tail physics, overshoot and settling. Use the graph editor or MCP/CLI calls. Retain distinct named actions and edit the same character.
5. Export a skeleton JSON and a texture atlas containing reusable **body-part textures**, not a sequence of complete character frames. The runtime evaluates bones, weighted meshes and motion curves live. Use animation state transitions, queues, crossfades and events to connect the character to gameplay.
6. Run the actual Rigby2D export and runtime review. The toolkit compares evaluated source and exported poses at five times per clip, checks attachment order and events, and looks for folded or collapsed triangles throughout the clips and specified crossfades. Check authored contact against independently set targets. Inspect the resulting pose and live playback before approving.

## Divide the work between tools

| Stage | Tool and work | Handoff |
|---|---|---|
| Visual development | Use ImageGen for lighting, palette and silhouette explorations. Resolve the selected character in Krita with a turnaround, expression poses, and full-body poses for the hardest actions. | One layered master with separate near and far parts, shared pivots, overlapping joints and replacement hand drawings. Review it at close-up and game size. |
| Blocking and staging | Use Blender to check camera framing, prop scale, body reach and contact arcs when props or depth make them hard to judge in 2D. Use the blockout to set targets and camera framing for the browser level. | Camera, prop dimensions, and reference poses for the rig and game. |
| Real-time rig and acting | Use Rigby2D or a licensed Spine editor as the source of the live rig. Author mesh weights, corrective poses, hand shapes, face and secondary motion in that editor. | One editable rig, part textures, named state transitions and events. Preserve the art registration and hand targets. |
| Drawn effects and scenes | Use OpenToonz for hand-drawn impact accents, smears or story scenes. Use Synfig for vector motion such as repeating environment effects or graphic transitions. Use Harmony for drawn sequences when an activated editor is available. | Timing and compositing references, or separate game effects and cutscene exports. Keep the playable character skeletal. |
| Game integration and review | Play the exported rig in the JavaScript game. Use Chrome to reproduce real input, inspect the exact frame on failures, and review the sequence at both normal camera scale and in close-up. Use FFmpeg for timing review when a motion capture helps. | Tested route and review notes on the exact build, with a correction and retest for every failed contact or transition. |

Before starting, run `doctor` and assign a named deliverable to each tool used on the game. Keep a single source of truth for the character skeleton so the game remains editable. For a platformer, first prove one chain such as takeoff → reach → grip → release → landing. Use the approved chain to set the bar for the rest of the movement set.

## AI operations

Use the toolkit's `rigby_author` operation with a JSON specification under project source:

```json
{
  "source": "production/hero.psd",
  "roles": {"left sleeve": "upperarm"},
  "sides": {"left sleeve": "l"},
  "edits": [
    {"op":"add_animation","name":"idle","duration":1},
    {"op":"set_bone_key","animation":"idle","bone":"head","channel":"rotate","time":0,"value":0,"curve":"easeInOut"},
    {"op":"set_bone_key","animation":"idle","bone":"head","channel":"rotate","time":0.5,"value":4,"curve":"easeInOut"},
    {"op":"set_bone_key","animation":"idle","bone":"head","channel":"rotate","time":1,"value":0}
  ]
}
```

The source can be a PSD with named layers, an existing .rigby file or a compatible skeleton export with its referenced textures. The rig property alternatively points to the toolkit's native weighted rig JSON; the adapter converts it to a genuine editable Rigby2D project. The animation plan selects method `rigby` and points to the specification. Set `animation.integration` to the directory inside the packaged game that contains the exported skeleton, atlas and part textures (for example characters/hero). Run the auxiliary authoring tool first, import the bundle into the game, and use the actual animation state in gameplay. The production animation stage reruns authoring and verifies the exact exported assets against the packaged game. The tool runs the CLI AutoRig or conversion, applies atomic edits, validates, exports, tests in Chrome and preserves both work file and browser bundle.

Add a `review` object to the authoring specification to exercise the project's hard transitions and contact windows. Replace the example names and values with those from the rig and action design.

```json
{
  "transitions": [
    {"from":"Jump","to":"Grab","at":0.18,"mix":0.1}
  ],
  "contacts": [
    {"clip":"Grab","anchor":"grip_socket","target":[16,58],"start":0.1,"end":0.4,"tolerance":1.5}
  ]
}
```

Times are in seconds. Contact targets and tolerances are in rig world units. Set the target from the staged prop or blocking reference before measuring the bone. During in-game review, measure against the actual prop or floor before any corrective root snap, then observe whether the character maintains contact through motion. The authoring check uses fixed targets for controlled rehearsal. The playable route supplies evidence for moving props, collision, input timing and recovery. The authoring report preserves failing clip names, times and attachments or contact distances, and the browser pose artifact shows an affected frame.

The full Rigby2D MCP server is available as a second AI service. Configure your client with the actual checkout and a project source folder:

```json
{"command":"node","args":["/absolute/path/to/game-development-toolkit/.tools/rigby2d/src/mcp/server.js","--root","/absolute/path/to/project/source"]}
```

Discover actual tools with `node .tools/rigby2d/bin/rigby.js tools --json`. Use the editor operations for mesh weight correction, FK and IK keys, curves, constraints, face controls, retargeting and lip-sync when relevant. The graphical editor is also available at [Rigby2D](https://rigby2d.com/editor/). Review the real project rather than assuming a tool's availability proves artistic quality.

For a test on the example project, copy the bundled production specifications via the example loader and run:

```sh
python3 studioctl.py produce skyline-relay-web rigby_author production/rigby-author.json
python3 studioctl.py produce skyline-relay-web blender_author production/courier-rig.json
```

## Other free choices

- BAG can render OpenToonz cartoon scenes and Synfig vector animation into browser cutscenes. See the [cinematic workflow](CINEMATICS.md).
- [OpenBone](https://openbone.io/) is another open-source Spine-style editor and runtime candidate. Its own site documents weighted meshes, IK and AI-oriented tooling. It has not been installed or locally verified in this toolkit.
- Spine requires a license to save and export. Its [trial](https://esotericsoftware.com/spine-download) excludes production exports. Harmony requires an activated license or limited trial. Its [raw game data](https://docs.toonboom.com/help/harmony-24/premium/gaming/about-gaming-book.html) can be integrated in a custom engine, but its Unity path is not a ready-made JavaScript runtime.

We prioritize the verified open-source tools for this project's browser animation pipeline. The licensed integrations remain optional.
