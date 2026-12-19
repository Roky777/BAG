# AI game development toolkit

The product is an executable production runner that an AI can use from its existing coding environment, with a browser control center for the developer. The developer gives the AI the repo and a game design document (GDD). The AI asks about decisions that affect the game and calls the runner to carry out the workflow. The runner tracks the approved brief, selects the next available task, calls available production tools, validates their files, and returns evidence and the next step. The final handoff includes the game, editable source assets, test evidence, and materials for a Steam release.

The quality ambition is AAA-level craft where the game needs it. The first implementation target is an original single-player 2D desktop game in Godot and GDScript. That gives us enough scope to prove character art, mesh deformation, acting, game feel, and release packaging together. Treat the engine, genre, and example below as proposed defaults for validating the toolkit.

## Current platform decision

New projects use the JavaScript web workflow at [Web game quality and iteration](workflows/WEB-QUALITY.md). The runner builds a self-contained static preview, captures it in Chrome, exposes the same rig in a close-up, and packages a portable web build. The control center preserves before-and-after evidence for feedback. The Godot sections below document the original prototype workflow, which is still available to existing projects.

## What goes in the repo

| Part | Purpose |
| --- | --- |
| `README.md` | Quickstart for handing the toolkit and a GDD to an AI. |
| `runner/` | Local command-line tool with JSON inputs and outputs. Stores project state and handles dependency order, validation, retries, and resuming. |
| `dashboard/` | Local browser control center for progress, playable builds, asset previews, reviews, and troubleshooting. It reads and acts through the runner. |
| `adapters/` | Integrations for environment checks, asset preparation, engine import and export, playtests, capture, audio, and packaging. |
| `workflows/` | Versioned definitions for each stage. State the task inputs, expected artifacts, dependencies, validation, and conditions for continuing. |
| `templates/` | Project brief, requirements and decisions, art and audio specifications, asset provenance, playtest records, and release checklist. |
| `skills/game-development/` | Optional entry point for agents that load skills. Teaches the AI how to call the runner and handle creative decisions. |
| `examples/first-game/` | Original reference project with a GDD, source art and rig, controls, gameplay captures, and test results. |

Build the runner and CLI first. Expose the same validated operations through a local MCP server so clients can discover and invoke them directly. The project keeps accepted decisions, open questions, task receipts, and evidence so a fresh AI session can resume from the approved state. [Agent Skills specification](https://agentskills.io/specification) · [MCP tool interface](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

## What the AI calls

These are proposed tool operations. The CLI and MCP interface use the same task definitions and workspace state.

| Operation | What it returns |
| --- | --- |
| `start_project` | A project workspace initialized from the GDD, available tool capabilities, and the intake task. |
| `next_task` | The next available task, its inputs, the exact deliverables, and any decision still needed. |
| `run_task` | The resulting files, validation results, and log, or a specific failure with recovery instructions. |
| `submit_artifact` | Validation for files made by the AI, a tool in the host environment, or a person. |
| `record_review` | The developer’s decision and the tasks to repeat if that decision changes earlier work. |
| `project_status` | The current playable build, evidence, open items, and the exact place to resume. |

For example, a character task asks for a design sheet and named transparent parts. If the host exposes ImageGen, the AI generates or edits the art there and submits the files to the runner. The runner checks the handoff, then makes the rig task available with the approved files and pose-test specification. If ImageGen is unavailable, the same task produces a workable artwork brief and accepts imported files. Art approval, rig deformation, and in-game animation each have their own checks.

The AI interprets the GDD, authors game code and creative assets within its capabilities, and evaluates the playable result. The runner handles versions, paths, repeatable commands, asset handoffs, and validation. Record each task as passed, failed, waiting for an input, or waiting for review. Keep routine jobs moving where they are independent. A repeated job reuses valid outputs when the inputs and tool version match. A failed or interrupted run leaves previously accepted outputs usable. Each review points to the exact build and evidence it covers.

An agent starting a project can use this instruction.

> Use the game development toolkit with this GDD. Start the project and ask about the decisions that affect the first playable. Run the available production tasks, then bring me the build, the gameplay capture, and the decisions you need before polishing it.

## Developer control center

The default view answers three questions immediately. What is running, what can I play, and what needs my decision? Show creative work in context so the developer can review a character in motion or a sound cue during gameplay. Keep technical logs one click away from the relevant task.

| View | What the developer can see and do |
| --- | --- |
| **Project** | Read the approved brief and current milestone, see what is running or blocked, and launch the latest playable build. Review the newest asset or gameplay clip beside its task. |
| **Pipeline** | Follow the dependencies from brief to release. Open a task to see its inputs, tool and version, attempt history, checks, output, and error. Re-run a failed task or its affected path. |
| **Assets and builds** | Compare versions of art and animation, audition audio, open the rig pose checks, and play or download a build. See which artifacts are accepted, where they are used, and what changed. |
| **Reviews** | Answer an open design question, approve a build or asset version, or request a change. Feedback can attach to a video timestamp, an art version, or a gameplay route. A decision is recorded against the exact artifact version. |
| **Tests** | Browse scenario results, failure captures, performance runs, and evidence from actual devices. Compare against a previous build and see which checks are awaiting human play. |

Example of the project view while one task runs and another needs review.

```text
Tower courier                              Play build 007
Milestone   First playable → Vertical slice → Desktop demo

Running     Importing the rig into Godot
Up next     Check the rail grab in a running scene
Needs you   Review the latest reach and landing clip

Build 007                             Activity
[Gameplay capture]                    Source art accepted
Play · Compare with build 006         Mesh deformation check passed
                                      Engine import started
```

### What the references contribute

- **GitHub Actions and Temporal.** A run graph is useful when you can drill into the history of an individual step. Use the graph for dependencies and the timeline to explain what actually happened in each attempt. [GitHub Actions visualization](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-the-visualization-graph) · [Temporal Web UI](https://docs.temporal.io/web-ui)
- **AWS Step Functions.** Its restart-from-failure behavior informs retry. Preserve completed work and replay the failed task or tasks affected by an input change. Keep each attempt visible. [Step Functions redrive](https://docs.aws.amazon.com/step-functions/latest/dg/redrive-executions.html)
- **Unreal Horde.** Show test history and detailed failure evidence next to the build. Give a game defect a scenario, capture, and log rather than reporting only a red status. [Horde Automation Hub](https://dev.epicgames.com/documentation/unreal-engine/horde-automation-hub-for-unreal-engine)
- **LangSmith and Langfuse.** Keep the individual agent and tool runs inspectable, and compare repeatable experiments on saved cases. Surface the inputs, outputs, and recorded decisions that explain a result. [LangSmith Studio](https://docs.langchain.com/langsmith/quick-start-studio) · [Langfuse experiments](https://langfuse.com/docs/evaluation/get-started/evaluate-experiments)

### How the screen stays accurate

Run the production process locally and serve the dashboard in the browser. The CLI, MCP server, and dashboard act on the same runner. The runner owns state and records task events with a sequence number, task and attempt IDs, the build or artifact reference, and short status text. Start with SQLite for state and local files for images, audio, captures, and builds. The browser reads a snapshot and subscribes to status updates using server-sent events. On refresh or reconnect, it reads the saved state and catches up. [SQLite write-ahead logging](https://www.sqlite.org/wal.html) · [Server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

Start with the project overview, task detail, build preview, review actions, and retry. Use real runner states such as queued, running, needs review, failed, and validated. Show an unknown duration as unknown. If the developer asks to pause, stop scheduling new work and show whether the current job is finishing or can be cancelled safely. Store each version of an accepted artifact so a change request can reopen only its dependent tasks while the previous playable remains available.

## Usage from the GDD to the build

| Stage | What the AI does | What the developer sees |
| --- | --- | --- |
| **Understand the game** | Read the GDD and any supplied references. Extract the audience, platforms, opening, core loop, intended feel, artistic direction, constraints, and definition of complete. Ask only when an answer would change the player experience, budget, feasibility, or production scope. Record reasonable defaults and the brief rationale. | A one-page brief, ordered unresolved questions, two concrete ways to handle a major ambiguity when relevant, and a small first playable scope. |
| **Prove the core loop** | Build the opening through a complete challenge and retry. Use rough art here to make tuning cheap. Play through normal inputs, including pressing early, rapidly repeating an action, failing, and trying again. | A playable build and a short uncut capture. Review whether the goal is understood, the controls feel right, and the challenge is worth another attempt. |
| **Prove the production pipeline** | Make one original character from source art through a deforming mesh, then animate and integrate the critical actions. Build one representative environment, score and mix the encounter, and create authentic first-run, failure, and success paths. | One polished vertical slice, the editable assets, and a list of remaining art, audio, writing, and engineering work. Review this slice before producing content at scale. |
| **Produce the agreed game** | Build by complete levels or encounters. Reuse validated tools and asset recipes. Run affected gameplay paths after each change. Keep unfinished assets marked and record the remaining work alongside the latest build. | A sequence of builds, footage showing material changes, and fixes tied to specific playtest findings. |
| **Prepare the release** | Package the target build. Test fresh install, input, pause, settings, end state, exit, and saving and resuming where applicable. Match store material to the build and assemble credits and disclosures. | A local release candidate with a version, test record, store assets, and submission handoff. The developer controls the public release. |

Treat each major requirement as something a player can do or observe. For example, “the courier catches a rail in midair” should link to a runnable scenario, an expected outcome, and evidence of successful and missed catches. A headless script pass and a playthrough of the exported game provide different evidence. This approach follows the long-horizon evaluation principle of checking full player journeys through real input. [CEGame-Bench preprint](https://arxiv.org/abs/2610.26098)

## Tool inventory and how to use it

Every registry entry records the tool’s job, official source, tested version and platforms, access or license requirements, exact invocation, expected inputs and outputs, a small test, common failure messages, and a usable fallback or handoff. Log the tool actually used and the result it produced. Keep paid services optional and ask before spending money or sending private assets to a provider.

| Job | First toolkit route | Evidence before accepting the output |
| --- | --- | --- |
| Engine, levels, and builds | Godot import and export commands. Use editor controls where they help inspect scenes and gameplay. | Open the project from a clean checkout, export with the pinned templates, and launch the packaged build on its target. [Godot CLI](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html) |
| Concept art and source parts | Use ImageGen for exploration and visual variants if available. Clean and separate the selected design into production layers in Krita. Preserve the layered source and export transparent parts and a pose sheet. | The character is recognizable in silhouette and consistent across views. Check alpha edges, hidden overlaps, expression consistency, and the art at actual gameplay size. [Krita animation workflow](https://docs.krita.org/en/user_manual/animation.html) |
| 2D rigging and mesh deformation | Prove a native Godot Skeleton2D and weighted mesh first. Add Spine Professional as an optional adapter after verifying its export, runtime, and redistribution terms on the target. | Run extreme bends, expressions, and attachment changes. Verify no visible tears or exposed seams, planted feet, stable hand contact, and clean render order. [Godot 2D skeletons](https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html) · [Spine Runtime](https://esotericsoftware.com/spine-godot) · [Spine export CLI](https://esotericsoftware.com/spine-command-line-interface) |
| Acting, gameplay animation, and effects | Author reusable actions and the specific poses needed for hero beats. Drive motion, camera, light, effects, and sound from gameplay events. Use hand-drawn replacement frames for silhouettes or expressions that deform poorly. | Review the same action in close-up and at normal game size. Trigger it through play, interrupt it, and test return to control. Capture the contact frame and the frames on either side. |
| Music, voice, and sound | Write the cue sheet before generating or sourcing audio. Use project assets, original foley, or explicitly licensed deliveries. Use FFmpeg for conversion, media inspection, and loudness checks. | Check loops, stems, clipping, overlapping effects, and the mix during representative gameplay. Listen through mistakes and retries as well as success. [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) |
| Testing and capture | Add headless checks for state and deterministic replays for supported actions. Use a running scene and the packaged game for visual and end-to-end tests. | Store the build identifier, target, input route, expected result, actual result, and a capture or log. Tag simulated input and any device still awaiting verification. |
| Release and asset records | Track shipped asset IDs, creator or provider, source files, receipts or license terms where applicable, and AI involvement. Prepare a Steam review checklist and store captures. | Review the build against advertised features and the current Steamworks Content Survey. File transfer and public publishing stay with the authorized developer. [Steam review](https://partner.steamgames.com/doc/store/review_process) · [Steam Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) |

When a tool cannot produce an approved deliverable, the handoff should be usable by either a person or another generator. Include the brief or prompt, reference traits, event timing, file format, naming, variants, ownership or usage needs, and the acceptance check. A music handoff might specify where a quiet intro gives way to percussion, which gameplay action gets the accent, and which stems to deliver so the mix stays flexible.

## First production recipe for an original character

1. **Define the performance.** Write the character’s silhouette, movement, personality, and emotion beats. Pick a moment with observable intent, physical contact, and two different reactions.
2. **Make the art.** Generate or sketch ideas, select one direction, and make a consistent turnaround, expressions, hand shapes, and clean separated art. Include paint behind joint overlaps and leave room around pivots. Keep source files and mark generated contributions.
3. **Build and test the rig.** Set scale and pivots. Add the skeleton, mesh topology, weights, hand and foot controls, prop attachment points, face layers, and draw order. Set the most extreme poses before spending time animating. Test a reach on the actual prop the player sees.
4. **Block and animate.** Start with the key poses, then review timing at full speed. Author the gaze shift, blink or hesitation, weight transfer, hand contact, expression change, and recovery where they tell the player something. Keep the take editable and use runtime events for contact and release.
5. **Put the shot inside gameplay.** Capture one clean playthrough and one interrupted or failed action. Check that a hand stays planted at contact, feet stay grounded where intended, expressions read at gameplay scale, and control returns at the right moment.

## How the toolkit earns its quality claim

- **Controls and flow.** Measure the time from input to visible response and from failure to retry on the target build. Ask first-time players to start without coaching and record where they hesitate, what they think the goal is, and whether they choose another run.
- **Writing and pacing.** Watch the whole opening, transition, challenge, and ending. Each beat gives the player a reason to take the next action. Review the first minute uncut before polishing isolated shots.
- **Animation and audio.** Inspect foot and hand contact, clipping, transitions, expression readability, camera framing, and the event that triggers each important sound. Record the same interaction before and after the polish pass.
- **Technical quality.** Set a performance target for named hardware and resolution. Test frame pacing, input options, aspect ratios, pause and focus loss, accessibility features in scope, and recovery from interruptions. Record results on the release build.
- **Human review.** Ask for feedback at the rough playable, at the representative quality slice, and before release. Feature tests can prove that actions work. Player sessions and creative review tell us how clear, satisfying, and expressive the experience is.

## How we tune the toolkit

1. **Log what actually happened.** Record the GDD revision, model, workflow, tool versions, inputs, artifacts, tests, manual intervention, elapsed time, and cost when reported. Keep traces connected to the task and protect credentials and private asset paths in diagnostics.
2. **Save failures as test cases.** Start with recurring cases such as an ambiguous GDD, a missing art layer, an arm mesh that breaks on a deep bend, a fake passing export, a repeated job after restart, and a playable scene people fail to understand. Give each case an expected result and observable evidence.
3. **Fix the layer that failed.** Change the intake if the requirement was misunderstood. Tighten the asset specification or validator if the wrong files passed. Fix the adapter if it called the tool incorrectly. Revise the gameplay and test it with humans if the controls work but feel weak.
4. **Run comparisons and keep a holdout.** Use the same model, tool access, GDD, and comparable budget for baseline and toolkit runs. Keep a second brief and several failure cases separate from the examples used to tune the workflow. Compare completion, defects, rework, player understanding, and replay interest. Report the number of trials and remaining unknowns.
5. **Consider model fine-tuning after the workflow is measurable.** If traces reveal a repeated, narrow model behavior that persists after tool and instruction improvements, test a trained variant against the same held-out cases. Candidates include extracting requirements into a stable schema or routing asset requests. Judge animation, play, and pacing from the running game and player feedback.

The dashboard shows before-and-after test results and the evidence behind each change. It keeps software correctness, asset validation, and human judgments individually readable. [Langfuse experiments](https://langfuse.com/docs/evaluation/get-started/evaluate-experiments) · [Model optimization workflow](https://developers.openai.com/api/docs/guides/model-optimization)

## First implementation milestone

Use a small original vertical arcade encounter as the first proof. A courier can catch moving rails and redirect momentum to climb a tower. One room is enough to test the first impression, teaching through play, a near miss, rapid retry, and a satisfying finish. The original character’s art, mesh and rig, gameplay motion, and short acting beat all need to be made for the encounter.

Build in this order.

1. Build the runner CLI and project state, with the GDD interview and requirements templates. Add the dashboard overview and task history as soon as the runner can emit real events. Demonstrate reopening the same project after a restart.
2. Implement and test a Godot export adapter, a capture job, and a gameplay check. Connect an image-generation handoff and verify its file validation with a real source asset. Test a failed action, a retry, and a versioned review in the dashboard.
3. Deliver the rough playable through the runner for direction review.
4. Build the original character and integrate it into the same encounter. Deliver the polished playable, editable source assets, and a capture. Run the same workflow through the MCP interface.
5. Package and test a desktop build, review the results with players, and revise the toolkit based on failures observed in the reference project.

Add genre and engine support when an actual second project needs it. The first milestone succeeds when the toolkit can take a brief through this whole process and produce evidence a developer can independently review.
