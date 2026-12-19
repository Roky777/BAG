# Voiceover production

Use the voiceover adapter for narrated stories, character dialogue, tutorial speech, reading lessons and spoken rhythmic lines. Keep the reviewed final audio packaged with the game so playback does not depend on a speech service at runtime. The converter runs from CLI, MCP and the dashboard.

## Select the voice

- **Azure Speech Neural** is the production candidate for Hindi/English code-switching. Use a multilingual voice, for example `en-US-AndrewMultilingualNeural`, and audition alternatives. Explicit language segments let the same voice read Hindi and English. Choose the child's preferred intelligible English model, then verify all vocabulary and isolated sounds by a qualified reader. See [official voice support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice), [pronunciation controls](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-pronunciation) and [REST setup](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech).
- Set `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` in the server environment and restart BAG. No key belongs in a JSON script or game build. This is a metered external service; use a provider account authorized for content production.
- **Local speech** uses macOS `say` with installed Hindi and English voices to produce offline draft tracks. Run `say -v '?'` to list voices. For example, Aman is an English (India) voice and Lekha is Hindi (India) on the development machine. Draft speech cannot pass the final voiceover audio check.
- **Recorded** speech accepts an actual approved recording for any line, including individual phonemes, songs or difficult sounds. Use it when a synthetic voice cannot produce a natural sound reliably. TTS generates speech, while melodic songs require a musical performance or separately produced track.

## Prepare a batch

Copy [the sample](voiceover-template.json) to `source/production/voiceover.json`. The written transcript may be Hinglish in Roman script for display. Supply spoken Hindi segments in Devanagari and English segments in Latin script. Keep the language tags explicit. Use one clip per dialogue line or teaching sound, and record its intended role. Rate is a percentage, pauses are milliseconds. IPA is optional for Azure and mandatory on each synthesized isolated-phoneme line; audition the real sound. Never substitute letter names or add an unintended vowel to consonant sounds. Recorded clips use project-relative audio paths.

Run:

```sh
python3 studioctl.py doctor
python3 studioctl.py produce PROJECT speech_generate production/voiceover.json
```

The project dashboard Tools dialog offers **Generate text-to-speech voiceover**. If `pipeline.json` has a voiceover source, the Audio workbench shows that file and its **Generate speech** action. Artifacts contain individual WAV previews, a manifest with observed durations and hashes, and a ZIP. The manifest intentionally records clip durations, not word-level alignment or visemes. Animate speaking beats from individual clips, or use independently authored timing/alignment for precise lip-sync and highlighting.

For production, listen to each clip, revise or use recorded replacements, extract the reviewed bundle to `source/game/audio/voiceover/` and set:

```json
"voiceover": {
  "source": "production/voiceover.json",
  "integration": "audio/voiceover"
}
```

Run the normal audio task with its cue sheet and representative audio input. BAG verifies the script, imported file hashes and durations, and tracks the reviewed speech manifest into capture, playtest and release. The audio reviewer must assess pronunciation, emotional delivery, consistent casting, intelligibility against music, and the timing of speech against animation. Child recordings remain outside this authoring adapter.

Use slow, clear spoken teaching cues over a ducked backing track. Keep the child-facing microphone separate from voice production. Singing, phoneme accuracy, accent fairness and lip-sync need their own creative or educational validation.
