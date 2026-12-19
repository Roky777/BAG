# Voiceover production

Use the voiceover adapter for narrated stories, character dialogue, tutorial speech, reading lessons and spoken rhythmic lines. Keep the reviewed final audio packaged with the game so playback does not depend on a speech service at runtime. The converter runs from CLI, MCP and the dashboard.

## Select the voice

- **Azure Speech Neural** is the production candidate for Hindi/English code-switching. Use a multilingual voice, for example `en-US-AndrewMultilingualNeural`, and audition alternatives. Explicit language segments let the same voice read Hindi and English. Choose the child's preferred intelligible English model, then verify all vocabulary and isolated sounds by a qualified reader. See [official voice support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice), [pronunciation controls](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-pronunciation) and [REST setup](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech).
- Set `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` in the server environment and restart BAG. No key belongs in a JSON script or game build. This is a metered external service; use a provider account authorized for content production.
- **Local speech** uses macOS `say` with installed Hindi and English voices to produce offline draft tracks. Run `say -v '?'` to list voices. For example, Aman is an English (India) voice and Lekha is Hindi (India) on the development machine. Draft speech cannot pass the final voiceover audio check.
- **Recorded** speech accepts an actual approved recording for any line, including individual phonemes, songs or difficult sounds. Use it when a synthetic voice cannot produce a natural sound reliably. TTS generates speech, while melodic songs require a musical performance or separately produced track.

## Direct and cast a performance

Treat each speaking character as a voice actor. Define personality, vocal age, warmth, accent and emotional range before casting. Audition at least two suitable voices against the same welcome, comic reaction, suspense, reassurance, celebration and reading samples. Choose the voice that feels natural across all of them. Save the approved voice profile and reference clips before producing the full script.

Write a short `direction` on each line describing the dramatic intention, timing, facial reaction and delivery. This becomes part of the manifest for the reviewer. Azure segments also support relative `pitch` (-20 to 20 percent), `volume` (-30 to 15 percent), rate and pauses. For example, give a playful greeting a gentle pitch lift, leave a short silence before a punchline, and slow and soften reassurance. Avoid pitching every line up. Use optional `style` and `style_degree` (0.01–2) only with a voice that supports that style. Declare verified style names in its profile's `styles` array. Check the rendered result because the service can substitute unsupported prosody. See [Azure expression and prosody support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice). Recorded takes are appropriate for laughs, gasps, playful breaths and dialogue the neural voice cannot perform naturally.

Listen to the audition at normal playback speed and in the actual game scene with music, facial poses and action. Assess emotional credibility, comic pauses, friendly Hinglish code-switching, consistent vocal identity and legibility. Request changes if the voice is stiff, monotonous, exaggerated, mismatched to the animation or difficult to understand. Rerender the affected takes and listen again. Read words, sentences and phonemes with calm, natural pronunciation and a consistent teaching accent. Avoid stylized emotional delivery for reading models. Keep audio cues tied to the actual scene timing and add genuine performed breaths or reactions where needed.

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
