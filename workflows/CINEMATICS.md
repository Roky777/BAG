# OpenToonz and Synfig cinematics

Use OpenToonz for editable cartoon scenes and Synfig for vector motion and effects. The toolkit renders authored scenes into browser-playable MP4 cutscenes. Gameplay characters continue using live skeletal animation.

## Set up the renderers

Install [OpenToonz](https://github.com/opentoonz/opentoonz/releases) or [Synfig Studio](https://github.com/synfig/synfig/releases) and run `python3 studioctl.py doctor`. The toolkit looks for `tcomposer` and `synfig` on PATH and in common macOS app locations. Set `OPENTOONZ_BIN` or `SYNFIG_BIN` to the renderer executable for other installations. For a custom OpenToonz resource directory, set `OPENTOONZ_ROOT` to the OpenToonz stuff directory.

Author the scene in the editor. Keep the original scene and any drawing levels, palettes, backgrounds or other resources together under the BAG project's `source/` directory. List those dependencies in the render spec so BAG can archive them and detect changes. OpenToonz project aliases such as `+drawings` depend on the editor's project settings, so include the project configuration and preserve its directory layout.

## Render and review

Choose **Render OpenToonz cinematic** or **Render Synfig cinematic** in the control center. Both operations are also available through the MCP production tool and CLI.

```sh
python3 studioctl.py produce PROJECT opentoonz_render cinematics/intro-render.json
python3 studioctl.py produce PROJECT synfig_render cinematics/transition-render.json
```

The JSON takes project-relative paths. OpenToonz uses a `.tnz` source and Synfig uses `.sif`, `.sifz` or `.sfg`.

```json
{
  "source": "cinematics/intro.sif",
  "fps": 24,
  "frames": [1, 72],
  "resources": ["cinematics/background.png"],
  "audio": "cinematics/intro-mix.wav"
}
```

Use the scene's authored frame rate and one-based inclusive frame numbers. The optional audio file is a premixed track aligned to the start of the selected range. BAG saves the editable source bundle, the MP4, a preview, a contact sheet and a media validation report. For an intentional static hold, set `expect_motion` to `false`.

Add the shot to `production/pipeline.json` once its MP4 is included in the game:

```json
{
  "cinematics": [
    {
      "name": "intro",
      "editor": "synfig",
      "source": "cinematics/intro-render.json",
      "integration": "video/intro.mp4"
    }
  ]
}
```

The capture stage rerenders declared cinematics and verifies that the packaged game contains the matching MP4s. Later changes to the declared scene sources, render spec or resources require a new capture review.
