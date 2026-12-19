# Professional character production

Use this workflow for every new character production, from a shape mascot to a quadruped or humanoid. New BAG projects select the production review contract in production/pipeline.json. Older projects retain their existing review contract until migrated. The agent owns the creative and technical corrections before asking the developer to judge the result.

## Production gates

New JavaScript projects set `animation_quality` to `production`. Complete the character recipe before the design review. Use the following sequence for a fresh project.

| Gate | Choose and use | Evidence required before moving on |
|---|---|---|
| Playable blocking | Use rough playable poses at the actual camera. Drive the hardest action with real input in Chrome. | [Playable, input capture and timed visual assessment](PRODUCTION-PIPELINE.md#playable-blocking) for the action before final art or rigging. |
| Design and acting | Storyboard the action in the game's camera. Use ImageGen for original exploration when the host offers it. Resolve identity, turnaround, limb overlaps and expressions in Krita or another layered editor. For 3D, resolve anatomy and range of motion in Blender. | Editable art source and at least two independent pose drawings for every required action. Include a view that shows where the character is going and what they touch. |
| Rig and deformation | Use Rigby2D for layered 2D in the browser, or Spine when the activated editor is available. Use Blender for a 3D mesh and GLB. Use OpenToonz or Synfig for authored sequences or effects when the scene calls for them. | Keep the rig editable, stress the extremes, check silhouette, layer order, joint overlap and transition shape. Rigby2D compares the export to the approved drawings and runs its existing motion and mesh checks. |
| Gameplay integration | Use the chosen runtime in the browser. Choose world-space hand, foot and prop targets from the actual level. Drive effects, sound and expression from gameplay events. | The packaged rig must exactly match the checked export. Drive the game in Chrome with the normal controls and observe every planned action. Require both a contact assertion where an anchor should hold and a visual assessment of weight, silhouette, timing and acting. |
| Review and release | Inspect each captured action at the proper camera scale and in close-up. Locate failures by route, action and timestamp. | A completed visual assessment on the exact capture. Fix failed cases at their source, re-export if needed, and recapture. Release checks the capture and playtest against the current game. |

For a fresh platformer first prove one difficult action in a small test room. For a climb, block a grip, pull, release and recover with the actual ledge dimensions before animating the full move set. For a run, use references that show the feet and the direction of travel. Key the support foot, body fall and push-off, then the swing and arm counter-motion. For acting, pose the gaze and body intention first and layer the blink, brow, mouth and secondary motion around the action.

In `production/pipeline.json`, set `character_production.representation` to `layered_2d` or `mesh_3d`. Record the actual `art_editor`, editable `art_source` and browser `runtime`. Set `animation.method` to `rigby`, `spine` or `native_rig` for layered 2D, or `blender` for 3D. BAG checks the selected adapter and the availability of Node, Chrome and FFmpeg. Use `python3 studioctl.py doctor` to see what can run on the current machine. The art editor field records the authoring handoff. For environment-only designs, set `design.kind` to `environment`.

For each required clip, add at least two `target_image` paths to ordered phases in the character design file. Use transparent PNG or WebP originals and meaningful times, such as a load and a pull-through. The design gate fingerprints the editable source and every approved drawing. On Rigby2D, add those same images and times to `review.pose_targets` before running `rigby_author` and importing the exported bundle. Other editors use the exact-export, independent browser and visual review gates. Their pipelines do not currently perform the Rigby2D pose-image comparison.

Tie each `motion_review.cases` entry to its `clip`. Include observable `silhouette`, `timing`, `transitions` and `acting` criteria. If the action has holds or support, add the `contact` criterion and a `contacts` array of actual channel names. Add an `assert_contacts` step with at least four observations per channel to its keyboard or pointer route. Explain any contact-free action in `contact_exemption`. See [in-game contact checks](ANIMATION-REVIEW.md#check-contacts-in-the-game).

The capture stage provides an assessment template filled with the capture ID, each case and the captured timestamps. Save the completed file as `production/animation-assessment.json` before approval. Use a measured timestamp for each case and write what the reviewer sees for each criterion. When any criterion fails, request changes with that evidence, correct the animation or geometry and use a new capture. A numeric check can identify a problem with contact or a mesh. The visual assessment is where the reviewer judges the action's direction, performance and weight.

## 1. Establish the character and motion target

Read the GDD. Identify the intended camera, gameplay scale, defining shapes, personality, materials, action requirements and interaction targets. For a supplied character, inspect its existing model and actual motion. For a new character, establish its own approved design. Study references for general movement principles and game feel while developing original artwork. Record the reference, observed timing, intended motion and chosen authoring tools.

Select relevant movement examples using the [300-game visual study](../research/POKI-CRAZYGAMES-300-ANIMATION-STUDY.md). Use its observations to identify the motion principles to reproduce with original art. Capture continuous footage or playtest when evaluating precise timing, response, audio or facial acting.

Create independently drawn key poses and breakdowns before producing the live rig. Include the important action silhouette at anticipation, contact, extreme and recovery. Review at the gameplay camera scale.

In the character plan, name the important actions and their timing beats before rigging, for example:

```json
{
  "actions": [
    {"clip":"reach","intent":"Look at the handle, extend, then grip with weight",
      "phases":[{"time":0,"pose":"ready"},{"time":0.12,"pose":"anticipate"},{"time":0.4,"pose":"contact"}]}
  ]
}
```

For professional Rigby2D productions, each planned action must have an exported motion case and an independent visual pose target. Choose the actions that carry the gameplay and character identity.

## 2. Prepare the master and registered art

Use ImageGen for original visual exploration where available, then use a layered art editor such as Krita to refine the chosen whole character. Maintain one clearly identified master and actual layer registration. Plan the full shape beneath occluded joints and draw replacement hands, expressions or directional views when needed. Preserve the consistent palette, contour weight, shading and joint volume.

The character specification accepts a new registration object. All coordinates are pixels on the full transparent master, and layer order is back to front.

```json
{
  "registration": {
    "master": "production/art/neutral-master.png",
    "layers": [
      {"name":"far_arm","image":"production/art/far_arm.png","offset":[12,40]},
      {"name":"body","image":"production/art/body.png","offset":[26,10]},
      {"name":"near_arm","image":"production/art/near_arm.png","offset":[68,40]}
    ]
  }
}
```

The normal character_review adapter composites the individual alpha layers and measures silhouette overlap and visible paint error against the independent master. The reference must be authored before assembling the parts. Keep intentional differences in the next approved master, not by weakening the comparison. A three-panel review shows the master, assembly and discrepancy. The quantitative result covers neutral registration. Inspect the rendered live rig and extreme poses as well.

## 3. Build and stress-test the live rig

Use the actual installed rig editor. In Rigby2D discover the supported tool schema with:

```sh
node .tools/rigby2d/bin/rigby.js tools --json
```

Choose operations that suit each character: detect_parts and autorig for aligned PSDs; make_mesh, auto_weight, set_weights and smooth_weights for geometry and joint treatment; add_constraint and set_constraint for IK and secondary motion; save_pose and apply_pose for authored pose libraries; add_face_control and set_face_control for controllable facial acting; set_attachment_key when a drawing change is needed. Inspect the result after each operation. Use Blender for 3D models, corrective shapes and blocking when appropriate. Use Krita, OpenToonz or Synfig for drawn corrective shapes, timing studies and effects when appropriate. Retain the editable sources and check the supported export path. Keep the playable character skeletal where the design uses a skeletal rig.

Use shape-aware geometry with enough vertices around actual bends. Place the pivot where the artwork moves, and adjust weights using extreme poses. Avoid stretching disconnected rigid cutouts through a joint that needs a continuous deformable surface. Check for self-overlap, outline discontinuity and inappropriate drawing order.

## 4. Author the movement in passes

- Blocking: strong whole-body poses, weight shifts, line of action, distinct silhouettes and deliberate contact timing.
- Breakdown: moving mass, curved trajectories, directional changes, planted foot and hand contacts.
- Interpolation: tune individual curve timing. Avoid uniform easing and synchronized limb motion unless the design calls for it.
- Secondary motion: hair, cloth, ears or tails have delayed reactions and settle according to their material.
- Acting: use gaze, expressions, breath and gesture with purpose. Add facial details after body timing works.
- Integration: rehearse real input, physics contact, release, interruptions, transitions and recovery. Match sound and effects to actual events.

Use project-specific motion cases in the Rigby2D authoring specification. The examples below are illustrative; replace names, times and thresholds with the action brief and the actual rig scale. The tests run on evaluated export poses.

```json
{
  "review": {
    "motion": [
      {"id":"head-loop","clip":"idle","anchor":"head","metric":"loop_gap","start":0,"end":1,"limit":0.5},
      {"id":"reach-travel","clip":"reach","anchor":"hand","metric":"minimum_travel","start":0,"end":0.4,"limit":12},
      {"id":"wrist-speed","clip":"reach","anchor":"hand","metric":"maximum_speed","start":0,"end":0.4,"limit":180},
      {"id":"wrist-cuff","clip":"reach","anchor":"sleeve_end","other":"wrist","metric":"maximum_separation","start":0,"end":0.4,"limit":1.5}
    ],
    "transitions": [],
    "contacts": [],
    "pose_targets": [
      {"id":"reach-contact","clip":"reach","time":0.4,"image":"production/art/reach-contact.png"}
    ]
  }
}
```

Distances are rig world units, speeds are units per second. minimum_travel is the maximum excursion from the start pose; loop_gap compares the two endpoints; maximum_speed measures sampled world-space motion; minimum_separation and maximum_separation track the distance between two bone anchors. Use authored contact markers distinct from the physical target for hand and foot contacts. A distance check alone cannot establish visual contact quality.

Pose targets are transparent, independently drawn character poses with the intended silhouette and costume, created before the reviewed animation. The exported Rigby2D character is rendered at the declared time. BAG normalizes the two visible silhouettes to a common maximum dimension and compares their alpha and visible paint. A silhouette overlap below 80% or normalized paint discrepancy above 16% fails the test. These are broad technical screening thresholds, not an artistic score. Choose the actual action drawings and compare the same angle and facing. The failed review screenshot shows the target and exported pose side by side when a pose target is the first failure.

Author cases for meaningful movement and limits including loops, symmetry or asymmetry, limb continuity, anticipated contacts and abrupt changes where appropriate. Review true gameplay transitions separately, including mirroring, input interruption, moving props and camera zoom. Do not validate an isolated sampled animation as a substitute for the playable interaction.

## 5. Review and correction

The agent must inspect actual rendered evidence at gameplay size and close-up, at normal speed and at difficult contact frames. Compare the rendered rig with its approved design; inspect alignment, fit, deformation, acting, timing, weight and readability. Use the previous failed revision as a local comparison when correcting an issue. Record the observed defect and timestamp, correct its underlying source, and rerun the relevant tests.

The developer judges creative direction and whether the game meets the brief. Automated checks cover measurable technical requirements, and professional artistic quality requires actual visual judgment. Do not approve a failed visual result because technical checks passed.

## 6. Benchmark different character families

Before claiming the workflow generalizes, produce independent original test characters: a limbless mascot (volume and expression), a humanoid (overlap, hands, feet), a quadruped (gait and contact), a flexible creature (continuous bending), and a rigid or armored character (articulation and weight). Choose a small meaningful movement challenge for each. Retain the references, editable authoring sources, playables, outputs and observed defects. These are validation targets, not completed examples.

## Research

- [Spine PSD import](https://esotericsoftware.com/spine-import-psd): layer names, positions and origin.
- [Spine mesh and weights guides](https://en.esotericsoftware.com/spine-meshes): topology, deformation and practical mesh authoring.
- [Harmony rigging with deformers](https://docs.toonboom.com/help/harmony-20/premium/deformation/about-rigging-with-deformers.html): maintaining hand shape along deformed limbs.
- [Animation Mentor blocking workflow](https://www.animationmentor.com/blog/5-key-steps-for-effective-blocking/): thumbnails, key poses, timing and facial acting.
- [Skullgirls animation GDC session](https://www.gdcvault.com/play/1020575/Animation-Bootcamp-Fluid-and-Powerful): clear action with gameplay timing restrictions.
- [Game feel GDC session](https://www.gdcvault.com/play/1022759/Game-Feel-Why-Your-Death): coordinated responsiveness and effects.
- [Bounded biharmonic weights](https://homes.cs.washington.edu/~jovan/papers/jacobson-2011-bbw.pdf) and [as-rigid-as-possible shape manipulation](https://cs.brown.edu/people/jhughes/papers/Igarashi-ASM-2005/main.htm): candidate algorithms for future shape-aware automatic mesh improvements. These research algorithms are not implemented by this review contract.
