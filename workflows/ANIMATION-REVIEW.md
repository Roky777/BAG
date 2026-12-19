# Animation production and review

Use the [300-game Poki and CrazyGames visual study](../research/POKI-CRAZYGAMES-300-ANIMATION-STUDY.md) and [earlier 50-game reference study](../research/POKI-50-ANIMATION-STUDY.md) to select motion examples relevant to the current GDD. Match the level of clarity and craft, with original art and gameplay.

## Visual development before rigging

Use [the character review tool](PRODUCTION-TOOLS.md#character-visual-development) to prepare a source-backed design review. Present early exploratory thumbnails and one selected design with turnaround, expression range, color and costume guidance, and action drawings. Check that the silhouette and facial acting read at game scale. Confirm the direction with the developer, then plan the animation breakdowns, art layers and rig. The Pip model and key-pose sheets demonstrate this workflow; the earlier courier rig is a technical demonstration.

## Asset and animation production

| Motion family | Authoring approach | Review evidence |
|---|---|---|
| Expressive character | Consistent turnaround, independent eyes/brows/mouth, articulated boots and gloves, weighted elbows/knees, side-specific hands | Idle, anticipation, action, contact, overshoot, and recovery at actual camera scale |
| Physics character | Separate physical state and visual pose, connected joints, planted contacts, secondary cloth and hair with inertia | Close-up with moving anchor, release, and landing |
| Vehicles | Separate wheel rotation, chassis pitch, suspension, steering, and driver follow-through | Uphill, jump, collision and recovery |
| Object or puzzle | Stable source and destination, object transfer interpolation, material or state change, clear local confirmation | Placement/transfer, failure or undo, completion |
| Fast action | Key poses with selective smears, motion trails, timed impact particles, readable camera and recovery | Normal speed capture and individual contact frames |

Map the selected actions to named events before producing source art. Use generated concept and part images when appropriate. Inspect actual transparency, fit the joints, and retain painted overlaps at the extremes of bends. Use a mesh or authored replacement frame for a pose that a rigid cutout cannot handle. Choose a renderer suited to the design. Never substitute unrelated motion for a required action.

## Review each rendered revision

The runner creates two clips and two contact sheets. Open them in the dashboard and attach feedback to the exact clip and timestamp. Frame sheets summarize images sampled at 0.5-second intervals; open the full clip at normal speed for timing. Review representative moments outside the samples when needed.

- **Silhouette and fit** — Does the original art look like one coherent character? Inspect joint seams, proportions, occlusion, flatness and costume fit.
- **Poses and acting** — Does a change in gaze, posture and expression communicate intent? Review anticipation, effort, contact and recovery in sequence.
- **Actual contacts** — Do hand/foot/prop anchors remain visibly attached while the rest of the body moves? Look at frames before and after contact; test moving targets.
- **Motion transitions** — Check continuity, weight, arcs, acceleration, overshoot and secondary motion across states. At normal speed, check for frozen limbs or abrupt snaps.
- **Game feel and staging** — Verify immediate readable response, camera, feedback, and quick retry at real gameplay scale. Assess audio directly in the running game when the capture lacks it.

For each problem record the clip, timestamp, observed symptom and specific expected correction. Request changes on the version and regenerate the affected route. Passes on automated geometry tests do not constitute approval of acting or production polish. Review a before/after pair at the same camera, scale, and speed.
