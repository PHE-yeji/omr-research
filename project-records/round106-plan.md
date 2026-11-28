# Round106: bounded multi-resolution source head evidence

**Goal:** Recover true missed piano heads and verify their resulting musical rhythm without replacing correct native readings or choosing a page by expected answers/counts.

**Root evidence:** Fresh page3 native2112 ×96/65 gives3104; three actual noteheads fail strict source-supported recovery there due weak model real/position scores. The adjacent3072 run reads these exact glyphs confidently. Eleven shared accepted proposals agree on musical attributes after reducing equivalent tuplet ratios; raw probability distributions can still change the owning rhythm decode, so note recovery is not proof of correct rhythm.

**Architecture:** A fixed, bounded pair of sizes (explicit primary factor, then one32px step smaller, capped as before). Preserve both untouched alternate predictions. Keep the primary scale's strict source-proved additions, examine a neighbor only for genuinely absent supported heads, and never override native symbols/tokens. For each source geometry identity, reject conflicting strong semantic claims; normalize ratio equivalence for comparison, not stored predictions. Re-run existing source tie and clef revisions before export.

**Constraints:** No relaxed global confidence thresholds, answer counts,曲名/页码 conditions, manual-reference inputs or whole-page winner selection. Keep seals, source pixels and original failed predictions. Preserve raw token fields; audit every source and scale. Private input/media/models/outputs stay local; source/tests/light summaries go to Git.

## Execution

- [x] Write failing selection, size-policy, conflict/native-preservation and source-hash tests; implement pure scale fusion and owning case creation.
- [x] Generate the two predetermined alternate sizes for all38 original inputs without score-reference input; preserve their separate raw predictions.
- [x] Replay all38 cases through all stages; establish independent source references for complete affected piano measures and compare pitches/voices/onsets/durations, plus old vocal/lyrics/slur/MIDI controls. Piano remains75/95; unresolved events are retained.
- [x] Run fresh-image pipeline with the same bounded size policy and inspect final score; preserve unresolved rhythm errors explicitly.
- [x] Run121 regressions and historical seals; push experimental PR #4. Whole-score/free-cadenza/complete-lyrics acceptance remains open. Final verification: `round106-verification.json`.
