# Design and review the game interface

Use this alongside the [animation production review](ANIMATION-REVIEW.md). The [312-game interface study](../research/POKI-CRAZYGAMES-312-INTERFACE-STUDY.md) provides references for original composition, navigation and feedback.

## Before the first playable

Choose two or three references by the problem they solve, such as a legible jump lane, a readable board, a fast first playable moment or a usable inventory. Draw the game's own screen sequence and decide the supported inputs and viewports. At least one drawing should show the screen at the actual play scale with a character, obstacle, route or board placed in context.

Use a single game-stage composition across the key screens. Establish scene framing, a wordmark if the game needs one, game-specific type and icons, material and color rules, surface treatment and transition behavior. Show how the focal object, action and supporting controls are prioritized with actual assets. For a platformer, leave room ahead of the character and reserve the corners for essential information. For a puzzle, give the board the most useful space and place tools next to their interaction. For management games, group information around the decision area and retain enough of the simulation to explain the result.

Decide whether the game starts directly or needs a short opening. A mode picker earns its place when the player has a meaningful choice such as solo versus local co-op. A story game may need a brief opening shot and one action. Keep input guidance near its first use and let returning players resume quickly. Show a small concept preview or sequence in early review together with the playable rough stage.

## Show the state that fits the game

| State | Composition and interaction | Evidence to capture |
| --- | --- | --- |
| Cold launch | Begin loading the playable slice as soon as possible. Use an original, lightweight scene or emblem if a wait is perceptible. Use measured bytes or completed loading tasks for determinate progress. Add a retry path for a load error. | Clean browser profile, first visible frame, load feedback if shown, and first accepted gameplay input. Use a realistically throttled connection for the load check. |
| Opening | Lead with the actual game world and a clear action, such as direct input, Play or Continue. Defer secondary choices. In a cinematic opening, allow skipping and preserve the next gameplay objective. | From a fresh launch to the first move, including visible and interactive states. |
| In play | Put score, health, timer and resources where players can glance without losing sight of hazards. Use anchored effects or a local marker when the information belongs to an object. Prioritize readable contrast and safe zones over ornament. | Normal scene, busiest scene, first-use input cue, and the smallest supported playable viewport. |
| Pause and settings | Keep the scene as visual context when possible. Resume should be first. Verify that play, timers and active gameplay audio stop as intended. Preserve focus and prevent input passing through the overlay. Keep audio and accessibility controls discoverable. | Open and close by supported input; verify state, focus, timers and audio on both sides. |
| Failure and retry | Show what happened from the game feedback. Offer a clear immediate retry or checkpoint return. Use a modal only when the player has a real choice. | One actual missed attempt, the precise failure feedback, response to retry and successful re-entry into play. |
| Result and progression | Show the outcome first, with the next action and earned result visible together. Retain just enough scene context to connect the result to the run. Use a map or chapter choice when progression needs it. | Finish a representative stage, advance or replay, then reload and verify saved state where applicable. |

An interface can be implemented with Canvas, DOM or both. Judge the actual composition, action hierarchy, control behavior and transitions at game size. A gallery of screens or a static score overlay cannot demonstrate the player flow. UI animation should clarify entry, exit and feedback without delaying input. Check reduced-motion behavior for non-essential effects and keep information readable when color or sound cues are unavailable.

## Collect evidence using BAG

1. Put screen sketches, original art direction, supported devices, the first input goal and the intended entry path in the brief. Include the two or three references and what you adapted from each.
2. In the prototype, run the first interaction with the normal browser entry. Show the opening, gameplay layout and a real retry before committing to full UI art.
3. During capture and playtest, use the independent browser route and real keyboard or pointer steps. Assert visible state or state text where possible. Name screenshots or timed motion cases for the screens you review. Canvas-only visual states can be captured and assessed by the reviewer. Use a fail/retry route and a success/next route, plus a paused-state check when the game offers pause.
4. Review the shots at normal speed and in the approved viewport. Reproduce actual screen, audio or input problems and recapture the corrected build. Keep open issues attached to the run, especially when an image looks polished but the flow stalls.
5. Keep the startup shell and in-game UI separate when supported by the host portal. Treat portal loading, input and back/navigation behavior as host integration evidence. Verify the standalone game and the intended embed separately when delivering for a portal.

### First review questions

- Can a new player tell what to do from the first interactive scene?
- Can the player see the next threat or target without looking away from the action?
- Do buttons, typography, motion, feedback and illustration feel like they belong to this particular game?
- Can the player pause, resume, fail and retry using the same device and controls?
- Did the final source capture show a real loading or error path, with no decorative waiting when the game was already ready?
