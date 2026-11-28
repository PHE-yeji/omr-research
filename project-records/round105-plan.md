# Round105: source opening clef and carried context

**Goal:** Correct pitches and displayed clefs when a genuine internal clef contaminates a bar's opening state, while retaining all internal changes and continuing full-score recognition work.

**Root evidence:** New-PDF source m18/19 lower staff opens in F4; genuine internal G2/F4 glyphs are correctly detected, but both bar-head clef tokens read G2. `_bar_state` overwrites carried context with those tokens, so `_events` misreads notes before the first internal clef. Existing pixel-clef verification also admits a small fragment of the bass-clef body as a percussion competitor because staff-line masking splits the glyph into disconnected strips.

**Architecture:** Version the pixel-clef reader with generic font templates and correct staff-mask reconnection. Use source glyph placement relative to the bar's actual first note, independently measured staff lines, full-glyph evidence and owning part/staff alignment. In a new reading only, correct an opening bar token to its proved source prefix, or retain its proved preceding end context when the conflicting value names a later internal glyph. Preserve layout, source IDs, internal clefs, raw predictions, time/key, voices, notes, lyrics and unrelated fields. Never insert an expected pitch or use source-specific measure IDs as a rule.

**Constraints:** Seal history, retain failed trials, compare the complete owning writer replay. Ambiguous/missing/cropped clefs must not propagate a guessed context. Include treble/bass/alto/tenor and octave/percussion negatives. Full generic inference stays separate from reference-only evaluation.

## Execution

- [x] Reproduce failed pixel competition and wrong opening/carry state with independent source crops.
- [x] Write failing complete-glyph and state-context tests; implement the minimal general fixes.
- [x] Produce new source-proved readings, replay all six PDF pages and older 32 inputs, and inspect every changed context/pitch.
- [x] Independently verify affected written notes/clefs and MIDI while preserving existing 126 vocal events, 93 lyrics, 24 slurs, 125 attacks and true ties.
- [x] Run fresh-image inference, appropriate regressions and prior seals; push code/tests/evidence on its own branch/PR. Whole score/free-cadenza/lyrics objective remains open until fully proved.

Ruling: source carry is limited to one physical staff with a proved previous ending clef; no cross-system guess is added. Candidate-staff scanning only proposes pixel inspections. Unexamined staves are not reported as failed pixel reads.

Ruling: complete-glyph reconnection uses a .35-staff-space vertical closing kernel because masking each true staff row can remove about .24 staff spaces plus rounding. Existing templates/acceptance thresholds remain; test complete fonts, octave variants, cropped glyphs and percussion/TAB negatives.

Ruling: the fresh third page uses native2112 -> alternate3104 for factor96/65, while the earlier diagnostic fixed3072. They must not be called byte-identical reproductions. Isolate the new clef stage on the same fresh prediction; its 14 corrected pitches preserve all other XML, while three weaker high-resolution candidate heads remain unresolved.
