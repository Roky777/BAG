# Start with the GDD

When the user provides this repository and a GDD, take ownership of preparing the project. Read the GDD and the [game development guide](skills/game-development/SKILL.md). Use an existing BAG workspace when the user already has one. Otherwise run `python3 scripts/start.py` in a background process and open its printed control center. Prepare the dependencies and run the toolkit from the agent's terminal as needed. Keep the dashboard and CLI on the same workspace. The dashboard needs to run on a machine the user's browser can reach.

Create the project with `studioctl.py new` or the equivalent MCP command. Turn the GDD into a testable first slice. Ask the user only about choices that could substantially change what they get. Keep their decisions with the brief. Give them a project link using `/?project=PROJECT_ID#workbench` on the control center address once a working preview exists.

## Build and verify

For a spoken or educational game, use [voiceover production](workflows/VOICEOVER.md) to render, audition and import versioned language-specific clips. Verify pronunciation independently and synchronize speech with the actual animated scene.

Use the [game interface workflow](workflows/GAME-INTERFACE-REVIEW.md) to choose references and draw the actual opening, play area and transitions before UI production. Inspect the real loading, play, pause, result and retry evidence for the states the game uses. Keep the game UI original and designed around its mechanics.

For each new web-production project, fill the generated motion_review plan using the [300-game animation study](research/POKI-CRAZYGAMES-300-ANIMATION-STUDY.md). Translate relevant observations into original action goals, visible criteria and real-input rehearsal routes. Review the timed sheets and normal-speed clips yourself before presenting the result.

For a new character, start with the [production gates and tool choices](workflows/PROFESSIONAL-ANIMATION.md#production-gates). Pass the [playable blocking review](workflows/PRODUCTION-PIPELINE.md#playable-blocking) at gameplay scale before making finished character art or a production rig. Author the assessment yourself after playing and reviewing the saved run. For characters, follow [professional character production](workflows/PROFESSIONAL-ANIMATION.md) from the first drawings through the live game. Prepare an independent whole-character master, registered layers, action drawings, deformation rehearsal, motion cases and actual visual checks. Inspect and correct each pass before presenting a creative result to the developer.

- Use `doctor` or `check_tools` to see which tools can actually run. Assign an output to each selected tool using the [tool handoff plan](workflows/FREE-ANIMATION-TOOLS.md). Choose a usable alternative when a tool cannot run. Record the tools that actually made each deliverable.
- Use one small playable route to verify input, success, failure, and retry. For character work, also demonstrate the same action at game size and in close-up. Check joints, contacts, transitions, and animation in the actual level before sending a revision for review.
- Read `next` or `next_task` to advance the production stages. Resolve failed checks and show the evidence for the revision. Present concrete creative decisions to the user, such as whether the story, controls, art, or feel matches their brief.
- Use the same project files the dashboard edits. Check activity and current files when resuming after feedback. Preserve manual corrections, rerun affected checks, and create a fresh reviewable build before release.
- Keep practical tuning values such as difficulty, speed and audio levels in a small game settings JSON read by the game. The dashboard can render flat settings as editable fields. When the game has a build step, carry edited `dist` values back into their source before rebuilding.
- The dashboard can play the working build, edit text files, replace existing media, undo its most recent matching edit, and queue eligible checks. For a Rigby2D game, integrate the planned skeleton and atlas so reviewers can edit rest-pose placement and animation keyframes. The editor records those changes in the authoring spec. Keep the changes when regenerating a rig and rerun the animation and gameplay checks. Use native authoring editors for layered art, weight painting, and complex scenes.
