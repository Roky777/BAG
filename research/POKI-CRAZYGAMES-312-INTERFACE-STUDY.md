# Web-game interface and layout study

Reviewed December 20, 2026. This study adds **312 distinct games**, with 156 from Poki and 156 from CrazyGames. The existing 300-game animation study and earlier Poki 50-game study remain separate. The new [per-game evidence index](game-interface-312.json) records the official game page, source clip, frames and concrete layout observation for every entry.

## What was reviewed

The broad pass sampled three ordered frames from each public catalog video, inspected together in labeled contact sheets. The clips represent 2,873.1 seconds of source media and 936 sampled frames. Games were selected round-robin by available catalog tags, including platformers, action, puzzles, sports, driving, management and recent titles. Slug, normalized name and preview URL were checked for duplicates against the earlier studies. Discovery tags describe how a game was found and can differ from its genre. This is a mixed reference sample, rather than a ranking, poll or measurement of player preference. [Poki categories](https://poki.com/en/categories) [Poki new games](https://poki.com/en/new) [CrazyGames new games](https://www.crazygames.com/new)

| Visible evidence in catalog sample | Titles |
| --- | ---: |
| HUD or status element | 181 |
| Playfield layout that carries important information | 87 |
| Visible action feedback | 55 |
| Selection, settings-like panel, shop or menu | 44 |
| Opening or title imagery, including promotional cards | 8 |
| Readable result, replay or reward cue | 7 |
| Interface could not be read reliably | 3 |

Labels overlap and count visible examples only. The edits and crops often omit the interface edges, loading, pause and other transitional states. A logo in a catalog clip demonstrates art direction and does not establish how the game opens. Loading and startup observations come from the live browser pass below. The study did not measure frame-accurate input latency, audio behavior, real-device comfort or competitive performance.

## Loading and startup in the live browser

Eleven distinct official game pages were attempted in fresh desktop Chrome profiles, including seven titles revisited for targeted interaction. Screens were captured around launch and again after input. Some sessions remained blank or were still loading during the observation window. No complete pause–resume cycle was verified in the external live sample. The Doodle Road follow-up ended after a local capture storage error, so its result screen was not counted. Portal loading, engine splash and game-owned UI were recorded separately where distinguishable. The sessions used a local desktop viewport and an ordinary connection, with no statistically useful benchmark inferred from timing.

| Reference | Direct observations | What to apply |
| --- | --- | --- |
| [Neon Challenge Legends](https://poki.com/en/g/neon-challenge-legends) | An engine splash led to a neon progress screen, then a side-on level with a click or keyboard start cue. Input moved play forward, displayed progress and introduced hold at the relevant obstacle. The start cue appeared again after the failed attempt. | Carry the same visual identity through loading and play. Put the first control and the next mechanic where the player needs them. |
| [Goods Master](https://poki.com/en/g/goods-master) | Opened directly onto a small shelf puzzle, with a level and moves above the board and a pointing hand on the object. | A small playable problem can serve as the opening. Use one guide gesture and give the board room. |
| [Master Chess](https://poki.com/en/g/master-chess) | The title and an angled board led through one Play action to a choice between opponents. The match used the same material palette, with clocks beside a large centered board. The close action asked for confirmation in a small centered panel over the dimmed match. | Give a menu a purpose. Use a single primary entry and display meaningful mode choices with distinct labels and icons. |
| [Going Up Rooftop](https://poki.com/en/g/going-up-rooftop) | An in-game mode selection screen placed the available story route beside two visibly locked modes. A hand cue pointed to the available choice. | If several modes are part of the design, distinguish available and locked without giving them equal emphasis. |
| [Screw Out: Bolts and Nuts](https://www.crazygames.com/game/screw-out-bolts-and-nuts) | A portal loader with cover art preceded an engine splash and the game's centered puzzle. The actual game placed slots above the board and used the sides for incidental imagery. | Keep the distinction between the host loader and game startup. Compose for the host iframe without turning unused sides into competing controls. |
| [Doodle Road](https://www.crazygames.com/game/doodle-road) | The entry was a wide drawing field with a car and finish marker, small top progress and a clear lower-corner Start action. | Make the goal visible before the player performs the action. A sketchbook treatment naturally frames a drawing mechanic. |
| [Wacky Flip](https://www.crazygames.com/game/wacky-flip) | Opened into a live tutorial with the character centered between the takeoff and a glowing finish area. One instruction described the jump and landing goal while the status and controls stayed near the perimeter. | Put movement instruction where it applies in the scene, and give the target a shape and location the player can find without reading. |
| [Karate Fighter](https://poki.com/en/g/karate-fighter) and [Rodha](https://www.crazygames.com/game/rodha) | Progress art or engine startup appeared during the recording. The short capture did not establish the completed first-play and pause flow. | Record the first genuinely playable frame separately from the first progress or branding frame. |
| [Adventure Jumper](https://www.crazygames.com/game/adventure-jumper) and [Brain Test](https://poki.com/en/g/brain-test-tricky-puzzles) | No usable in-game opening was captured during the initial pass. Their catalog playfield evidence stays in the broad sample. | Leave inaccessible states unclassified and retest when they matter to a specific comparison. |

## Patterns worth adopting

| Design problem | Observed examples | BAG decision |
| --- | --- | --- |
| Make the screen feel like the game | [Toximass](https://www.crazygames.com/game/toximass) uses dark rooms to frame a green character. [Rodha](https://www.crazygames.com/game/rodha) puts its action on a sparse line-and-shape stage. [The Pillar](https://poki.com/en/g/the-pillar) embeds puzzle panels into the scene. | Design the stage, camera, surfaces, type and feedback as a system. For an action game, show the character, threat and next objective in one composition. |
| Preserve attention during play | [Ragdoll Soccer 2 Players](https://www.crazygames.com/game/ragdoll-soccer-2-players) keeps timer and score in a tight top cluster. [Desert Worms](https://poki.com/en/g/desert-worms) combines essentials into a top strip. [Cat Ghost Hunter](https://poki.com/en/g/cat-ghost-hunter) binds progress to the action zone. | Reserve stable screen positions for ongoing metrics. Attach short feedback to the thing that caused it. Test the most crowded actual scene. |
| Give complex systems room | [Roller Coaster Builder 2](https://poki.com/en/g/roller-coaster-builder-2) uses tabs and a tool strip for editing. [Block Car Lab](https://www.crazygames.com/game/block-car-lab) separates assembly and testing. [Idle Forest Defense](https://www.crazygames.com/game/idle-forest-defense) keeps the arena next to its upgrades. | The genre determines useful density. Preserve the preview alongside meaningful decisions and tuck advanced controls away from the first action. |
| Make feedback and continuation obvious | [Numbers Match 2448](https://poki.com/en/g/numbers-match) shows a new best and one clear Next action. [Hangman](https://www.crazygames.com/game/hangman-cfc) acknowledges a correct result without losing the board. [Octagon Hype: Arena](https://www.crazygames.com/game/octagon-hype-arena) announces the knockout where it happens. | Give the consequence first and a prominent way forward second. Preserve the board or arena if it helps explain the outcome. Minimize the delay before retry. |
| Avoid startup that only looks fast | Neon Challenge Legends carries its look through the loader and play. Screw Out shows why the platform and game screens need separate checks. | Use a small first download, show meaningful loading feedback only when there is a wait, and measure the first accepted gameplay action as a separate event. [Poki onboarding](https://developers.poki.com/guide/easy-access) [CrazyGames first-frame guidance](https://docs.crazygames.com/resources/getting-to-the-first-frame/) |
| Treat pause as a real state | Catalog footage does not establish whether a pause icon freezes play, audio or timers. CrazyGames emphasizes understandable controls and readable content in actual embeds. | Test the supported pause input, Resume focus, suspended timers, audio and the transition back to play manually on the target viewport. [CrazyGames gameplay requirements](https://docs.crazygames.com/requirements/gameplay/) [CrazyGames quality guidelines](https://docs.crazygames.com/requirements/quality/) |

## Example application for a landscape platformer

Start with a playable room and a strong environmental composition. A small original title can disappear on the first intentional input. At opening scale, the approach, grab surface and landing path should already be readable. Show the first control beside the relevant world interaction. Keep pause and sound away from the ledge and reserve progress indicators for information that affects the current attempt.

Use a brief contextual pause overlay with Resume as the primary action. Keep the same visual language for a checkpoint cue and the final result. If the player misses a jump, show the fall and return quickly at a recognizable spot. A completion screen can retain the finished scene, name the achievement and present a single primary next action.

This screen flow and the evidence needed for review are now part of the [BAG game interface workflow](../workflows/GAME-INTERFACE-REVIEW.md).
