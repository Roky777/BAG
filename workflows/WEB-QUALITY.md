# Browser game quality and iteration

## What to take from Poki

I opened Poki’s catalog and the live pages for Drive Mad, Level Devil, and Blumgi Slime. I also reviewed the listings for Stickman Hook, Monkey Mart, and Subway Surfers and Poki’s own developer criteria. Treat these as references for particular qualities. Keep the game’s characters, art, levels, audio and presentation original.

| Reference | What to study | How to use it |
| --- | --- | --- |
| Drive Mad | Its first screen shows the vehicle, the route, and a directional arrow right in the level. The wheel and body movement carry information about balance. | A new player should see the actionable object and where to go. Make physics feedback legible without reading a block of instructions. [Drive Mad](https://poki.com/en/g/drive-mad) |
| Level Devil | The goal is an exit door. Surprise traps make the outcome different from the player's first expectation. | Make the goal clear enough that the challenge can be unexpected. Watch a first failure and retry together when tuning the result. [Level Devil](https://poki.com/en/g/level-devil) |
| Blumgi Slime | The player holds to charge the leap, then releases. A small set of inputs can express different jump strengths. | Show charge through pose and silhouette. Keep the button response, takeoff, landing and recovery recognizable even in a muted recording. [Blumgi Slime](https://poki.com/en/g/blumgi-slime) |
| Stickman Hook | Starting and releasing a grapple changes direction and momentum. The attachment itself explains what just happened. | Keep the hand or rope attached through camera motion. Use follow-through on release and show where the player can go next. [Stickman Hook](https://poki.com/en/g/stickman-hook) |
| Monkey Mart | The character collects and stocks by moving through the shop. Production, restocking, and upgrades extend the same loop. | Let physical actions advance the goal. Teach refinements after the player has done the basic action. [Monkey Mart](https://poki.com/en/g/monkey-mart) |
| Subway Surfers | Distinct action poses help an audience read lane changes, jumps, rolls, obstacles, and rewards at speed. | Test a fast segment at the actual display size. Keep pose, camera and sound aligned with the gameplay events they communicate. [Subway Surfers](https://poki.com/en/g/subway-surfers) |

Poki’s published guidance separately checks accessible onboarding, mobile and desktop technical quality, Web Fit and Player Fit. Its platform can show aggregate audience measures that a local test cannot reproduce. Use local measurements and player sessions. Record their sample size and device. [What Poki looks for](https://developers.poki.com/guide/what-we-look-for) · [Onboarding and load guidance](https://developers.poki.com/guide/easy-access) · [Web Fit testing](https://developers.poki.com/guide/web-fit-test) · [Player Fit testing](https://developers.poki.com/guide/player-fit-test)

## A reviewable quality pass

1. **Collect comparable evidence.** Record the first 30 seconds, one success, one failure and retry, and one animation close-up. Use the same route, viewport, and frame rate for two versions. Keep the running build beside the capture.
2. **Describe the visible problem.** Attach feedback to a build or timestamp. Name the symptom and expected outcome. For example, “At 2.2 seconds the glove covers the courier’s face. Move the grip beside the face and keep the hand fixed relative to the rail.”
3. **Tune the component that failed.** Move the interaction geometry when contact fails. Rework poses and weights when the reach loses its silhouette. Change the first room when the player misses the goal. Use input timing, camera frame, reaction and sound at the same event.
4. **Check the repair in context.** Inspect art fit, planted feet, hand contact, transition and recovery in the close-up. Play the full action through the normal camera and retry it. Launch on a narrow viewport and on a real touch device when available.
5. **Preserve the decision.** Approve the exact version only after reviewing it, or request a new pass. The toolkit keeps earlier releases and dated decisions, so people can compare what changed.

Useful first-pass measurements are load bytes, time to the first playable frame, first-input response, viewport overflow, errors, and failure-to-retry time. Agree on budgets per game and device. The local Chrome launch time is a development measurement. It cannot substitute for testing on representative devices or real network conditions.

## JavaScript project contract

Put a self-contained static build at `source/game/index.html` or `source/game/dist/index.html`. Optional bundlers are fine as long as the output is portable. Use local, relative asset URLs and no external runtime downloads. The runner packages the same staged files it launches.

Expose `window.gameToolkit` after loading the first playable frame. Implement `ready`, `observe()`, `check(mode)` and `frame(mode, timeSeconds)`. The browser runs this API only as project-owned inspection code. Tests should drive the game’s usual controls and inspect its state rather than declaring pass based on screenshots or static metadata. The sample attaches both mouse or touch and keyboard to the same control actions.

| Mode | What the page supplies |
| --- | --- |
| Preview | `ready` becomes true once the scene is usable. `observe()` returns concise measurable state. The runner also opens a wide and narrow viewport. |
| Poses | `check("poses")` returns boolean checks for `weighted_mesh`, `reach`, and `recovery`. Add project-specific controls such as planted feet and moving contact. |
| Playtest | `check("playtest")` returns `launch`, `contact`, `failure`, `retry`, `finish`, and `save`. `contact` is the core interaction. Routes may use deterministic inputs, and the dashboard labels them automated. |
| Capture | `frame("capture", timeSeconds)` renders the normal game, and `frame("character", timeSeconds)` renders an animation study from the same rig. Set the two durations in `toolkit.json`. Review audio in the playable build. |

See [Skyline Relay’s browser code](../examples/web-game/game/game.js) and [its artwork and rig](../examples/web-game/game/rig.js) for an example.

## Animation review reference library

Use the [300-game animation study](../research/POKI-CRAZYGAMES-300-ANIMATION-STUDY.md) and the [animation production and review workflow](ANIMATION-REVIEW.md). Each browser capture now produces a deterministic half-second visual contact sheet for the gameplay and character study. Review these alongside the full clips.
