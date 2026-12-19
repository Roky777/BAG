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

## Reference-informed motion rehearsal

New web-production projects contain a `motion_review` object in production/pipeline.json. Fill it before design review, using game IDs from [the study dataset](../research/animation-300.json). Choose examples based on a motion problem. Explain what is visible in the reference and how the original game will apply the principle. Add a case for each core action and important transition. Each case names an independent route and concrete visual criteria. Use the applicable categories from silhouette, deformation, contact, timing, transitions, acting, secondary_motion, feedback, camera and environment.

For example, James Gun (131) illustrates swinging around a visible point of attachment. An original wall grab might have a stable contact anchor, a recovering body swing and a face that looks toward the next ledge.

```json
{
  "references": [
    {"id": 131, "principle": "Body swings around a visible hand contact",
     "adaptation": "Anchor the hero to a moving ledge and let its body settle"}
  ],
  "cases": [
    {"id": "grab", "action": "Wall grab", "route": "primary",
     "criteria": {"contact": "Hand stays on the ledge through body swing",
                  "acting": "Eyes look at the next ledge before release",
                  "transitions": "Release carries momentum into the next jump"}}
  ]
}
```

In the named route, use the actual game inputs and add a motion sampling step immediately after the input that starts the action. For example, if Space triggers a grab:

```json
[
  {"action": "key_down", "key": "Space"},
  {"action": "motion_samples", "case": "grab", "count": 12, "interval_ms": 80},
  {"action": "key_up", "key": "Space"}
]
```

Include the existing route assertion and other gameplay steps. Each sample sequence captures 3–24 frames, at a requested interval of 50–500 milliseconds, with up to 120 samples per route. Actual elapsed timestamps accompany each capture because browser screenshot latency varies. Use separate cases for release, start/stop, reversal, moving targets, impacts and failure recovery as relevant. A route may include multiple cases.

Capture runs these routes on the normal game entry and publishes the screenshots, timestamp-labeled contact sheets, reference observations and criteria to the workbench. Inspect the samples individually and review the full rendered clips. Correct art, rig, timing and integration defects before approving. The sample mechanism establishes actual input-driven evidence; visual judgments still require inspection. The release workflow checks that the approved game and rehearsal route versions match. Existing plans can add motion_review to use this contract.

## Additional production research

- [Unity blend trees](https://docs.unity3d.com/cn/2018.3/Manual/class-BlendTree.html) demonstrate synchronizing related locomotion cycles by their foot-contact phases. In JS, align walk and run contact beats when crossfading.
- [Epic motion warping](https://dev.epicgames.com/documentation/unreal-engine/motion-warping-in-unreal-engine) demonstrates aligning movement with world interaction targets. In JS, map a reach or climb to the actual anchor and test moving targets.
- [Epic pose warping](https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine) demonstrates adjusting stride and orientation for changing movement. Apply the principle in the chosen skeletal runtime; match stride distance to movement speed and preserve contacts during direction changes.
- [Demon's Souls animation director and creative director interview](https://blog.playstation.com/?p=347561) describes staged combat performance. Block expressive starting, anticipation, strike and recovery poses, then adjust input responsiveness in the live game.

## Check contacts in the game

Evaluate the rendered rig after animation transitions, constraints, facing changes and gameplay root motion. Asset-level mesh and anchor checks complement an in-game test. A planted shoe should stay near the same point on the floor through the support phase. A hand should stay near the world-space hold through the pull and release into a readable reach. Give each hold a fixed target for its full support phase. Inspect the start, stop, reversal, landing, interruption and ledge transfer at game scale and close-up. Keep an acting beat sheet with the character's intention, gaze, expression and recovery for those same events.

A project can expose `gameToolkit.contactTrace()` as a rolling buffer of up to 600 frames. Each frame has `contacts` entries with a channel, a world-space target `[x,y]` and an actual `[x,y]` from the drawn rig's anchor. Record entries only during the intended support or hold window. An independent browser route can assert contact error after driving the normal game with keyboard or pointer input. Use project units and give each contact enough samples to cover the phase. Failures report the worst frame and mean error.

```json
{"action":"assert_contacts","channel":"hand_near","min_samples":8,"max_error":5}
```

Check that the targets themselves stay planted and that both limbs and the transition are visible in capture. A small residual between an anchor and its target establishes contact alignment. Performance, facial acting and the silhouette still require visual direction and review.
