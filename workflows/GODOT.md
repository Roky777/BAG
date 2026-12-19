# Godot 2D integration

## 1. Start with the project and the first playable

Call `next_task` or `studioctl.py next PROJECT` after opening a project. Review the supplied GDD with the developer. Write the decisions and what the player should be able to do into a short Markdown brief. Use the launcher of the final game as the launcher of the prototype. Once `project.godot` is in the returned game folder, running the prototype task imports the project and builds a playable preview if a preset exists. The developer can review that run while the exported game remains available.

A project may give the toolkit a Web preset for preview and one or more desktop targets. Match the names to `export_presets.cfg`, use the GL Compatibility renderer for Web, and turn Web thread support off for the broadest local preview compatibility. Keep the config in `source/game/toolkit.json`.

```json
{
  "capture_seconds": 12,
  "exports": {
    "Web": "Web",
    "macOS": "macOS",
    "Windows": "Windows Desktop",
    "Linux": "Linux"
  }
}
```

The plan permits any subset. An export result gives package validation evidence for the selected targets. It does not prove that a target was physically played.

## 2. Complete art, rig and audio handoffs

For art, submit the concept image, a source package (ZIP, Krita, OpenRaster, or Photoshop) and provenance JSON. Keep the parts with overlapping paint at bend points, clear pivots, layered face shapes, and gameplay-resolution previews. Source packages can include the generating script for original editable shapes, as the example does. The provenance file contains a non-empty `assets` array. Each record needs `name`, `origin`, and `usage` plus any license and AI-generation information that applies.

For audio, submit a sound file and a cue sheet that names the triggering event, entry, intended timing and volume relative to dialogue or other cues, loop information if relevant, and source rights. The adapter checks that audio decodes and reports peak and mean levels. Audition it during the action and after rapid retries. If the approved asset needs a different tool, keep the same deliverable and validation contract and hand over the cue sheet and the prompt.

## 3. Expose gameplay checks through the real entry point

The game reads `OS.get_cmdline_user_args()`. The toolkit executes the same project scene for each route. It expects one line starting with `TOOLKIT_RESULT ` followed by JSON containing a `checks` array. Each check has a meaningful `id`, a boolean `passed`, and a `detail` showing what was observed. After emitting a result, quit the scene.

```gdscript
func emit_test_result(checks: Array) -> void:
    print("TOOLKIT_RESULT " + JSON.stringify({"checks": checks}))
    get_tree().quit()
```

| Game argument | Contract |
| --- | --- |
| `--toolkit-poses` | Required checks are `weighted_mesh`, `reach`, and `recovery`. Inspect the actual mesh weights and the hand's contact position in the runtime rig. Add intermediate frames and intense poses where that character needs them. |
| `--toolkit-playtest` | Required checks are `launch`, `contact`, `failure`, `retry`, `finish`, and `save`. Send inputs through the normal controls. For a different genre, treat `contact` as the important mechanic that interacts with the world. Use an isolated test save. Report other paths such as pause, screen resolution, or controller mapping when in scope. |
| `--toolkit-capture` | Make a deterministic short input route while rendering the normal game. Godot's movie writer stores video and sound. The adapter packages the result as an MP4 plus a still. Keep the opening and both success and failure visible when capture length allows. |

For reference, read the [courier rig](../examples/first-game/game/courier.gd) and the [example input routes](../examples/first-game/game/game.gd). Keep passed assertions in code and the gameplay handoff in the dashboard. A simulated route and a human review remain separate records.

## 4. Review and release

Ask the developer for explicit approval of the initial direction and the representative slice. A request for changes makes downstream work wait. Run the changed task again to generate new artifacts and present the new version. The previous build stays downloadable. Before publishing on any platform, launch a clean install on the supported hardware, test real input and frame pacing, match store claims to the build, and confirm credits and disclosures.
