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
6. Run the actual Rigby2D export and runtime review. The toolkit compares evaluated source and exported poses at five times per clip, checks attachment order/events, and renders live WebGL playback and 30 FPS evidence. Inspect visual quality and correct problems before approving.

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

- [OpenToonz](https://opentoonz.readthedocs.io/en/latest/create_animations_using_plastic_tool.html) supports cutout and deformable mesh animation. It is a strong film and cinematic option, but a tested live game-runtime bridge is still needed.
- [Synfig Studio](https://www.synfig.org/) provides vector tweening, bones and skeleton distortion. It is a useful free tool for 2D cinematics, with a separate export/integration workflow for live browser games.
- [OpenBone](https://openbone.io/) is another open-source Spine-style editor and runtime candidate. Its own site documents weighted meshes, IK and AI-oriented tooling. It has not been installed or locally verified in this toolkit.
- Spine requires a license to save and export. Its [trial](https://esotericsoftware.com/spine-download) excludes production exports. Harmony requires an activated license or limited trial. Its [raw game data](https://docs.toonboom.com/help/harmony-24/premium/gaming/about-gaming-book.html) can be integrated in a custom engine, but its Unity path is not a ready-made JavaScript runtime.

We prioritize the verified open-source tools for this project's browser animation pipeline. The licensed integrations remain optional.
