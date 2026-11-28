# Round104: distinguish slurs from non-adjacent ties

**Goal:** Restore source-written repeated attacks suppressed by false ties while continuing the full OMR objective. Correct note fields alone do not prove correct playback.

**Architecture:** Capture the exact kept tie pairs and decoded events from the pinned owning writer without modifying it. A new source-supported case revision may change only a start token's tie flag when the same-staff, same-bar, single-voice sequence contains independently supported, ordinary different-pitch notes, with non-overlapping decoded timing and one continuous source curve spanning the endpoints. Preserve native predictions, token fields other than that tie flag, and all source symbol IDs. Use the unchanged writer for every downstream replay; no runtime patch is required in recognition consumers.

**Evidence:** Round103 source m13 and m31 have D–E–D, but owning `_drawn_ties` accepts D→D and `_attach` suppresses the slur. MIDI emits only one D4 attack in each group. The generic rule must not use these measure numbers, pitches or an expected count.

**Constraints:** No edits to sealed rounds or vendored upstream code. Manual references are evaluation-only. Preserve genuine adjacent ties, chord/sustained notes, alternate voices, grace notes, cross-bar/system ties and ambiguous evidence. Public Git contains code and light records only.

## Execution

- [x] Capture owning pairs/events and reproduce current note, slur, tie and MIDI failures.
- [x] Write failing synthetic and local source controls, including erased/interfering glyphs, uncertain voices, overlapping duration, chords, graces, real ties, cross-bar/system cases and input hash mismatch.
- [x] Implement the generic source-supported tie revision and exact replay/provenance checks.
- [x] Replay the six-page PDF plus the previous 32 inputs; inspect every changed case. Verify original notes/lyrics/rhythm, true ties, slurs and actual MIDI, with complete fresh-image inference as a separate check.
- [x] Run earlier tests, preserve failed probes, verify history seals, and push a separate branch/PR with honest remaining limitations.

## Completion scope

This round is an incremental repair. Full piano rhythm, score merging, clefs/octaves, complex voices, lyrics/melisma, all previous scores/images and the free-cadenza objective remain open until independently verified.

Ruling: preserve original native prediction files and symbols; apply the two proved tie-flag corrections only in a newly versioned reading. This is deliberately more precise than preserving every erroneous derived token value forever.

Ruling: a head has source-pixel/unique-HOMR support plus .95 class/position/voice/alter confidence; .99 exact duration-class probability is not needed to identify an already-owned filled head. No duration class is changed. The initial stricter zero-proposal diagnostic is retained.

Ruling: the new stage replayed all 32 older inputs and found no changes; full downstream export replay therefore focuses on all six new-PDF pages and a completely fresh original page. This is not a new GPU inference claim on all 38 originals.
