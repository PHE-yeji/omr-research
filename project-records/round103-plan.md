# Source-supported local notehead recovery

**Goal:** Continue the full OMR goal by recovering source-visible missed notes while retaining correct native pitches, clefs, rests, lyrics and unrelated rhythm. Full-score acceptance remains required separately.

**Architecture:** Preserve the native reading and symbol identities. Compare alternate-scale symbols with independent HOMR geometry and original pixels; append only proven absent heads into a new reading. Do not replace the page with the alternate prediction. Existing native symbols/tokens stay intact; test whether the owning writer can recover timing with the newly available source note. If it cannot, preserve that failure and investigate the actual rhythmic group.

**Community comparison:** Test external MusicOCR commit `545b484354f997629671b642a69c6db0590a0b64` (`musicocr/engines/copisteria/detect.py` and `second_pass.py`) against cached predictions from the same original image. Do not copy unlicensed upstream code into this repository. Its union/explicit-gap scheme is an experimental comparator, not a proof of correctness.

**Tech:** Python 3.12, pinned Copisteria writer/reader, original image pixels and independently extracted HOMR noteheads. Production code must not load evaluation references.

## Constraints

- Use a new round and new output directories; preserve all sealed history.
- Manual transcription, expected note counts and source-specific measure/pitch lists are evaluation-only.
- Native accidental/clef/key and source IDs cannot be replaced wholesale by alternate predictions.
- A higher note count is not evidence of improvement. Check pitch, onset, duration, source glyphs and negative controls.
- Keep public Git free of original scores/images, model weights and generated exports.

## Execution

- [x] Diagnose detection/reader/writer boundaries and run the external community comparator.
- [x] Write failing positive and negative tests for missing-head proposals: same original, unique geometric support, native absence, source pixels, matching staff context, and preservation of native tokens.
- [x] Implement the source-supported append operation and replay the owning writer.
- [x] Evaluate the six-page PDF and the prior 32-image cohort, including the verified B-natural regression. Inspect changed source crops; do not auto-promote unverified changes.
- [x] Exercise a fresh-image entry with new geometry/OCR and run older regression suites.
- [x] Record actual results and remaining failures, run portable CI checks, and push the branch for review.

## Review focus

Ledger notes, adjacent chord members, overlapping detections, duplicate geometry, different source pixels, changed staff grids, grace notes, non-note glyphs, uncertain accidental/voice, and newly changed rhythmic interpretation all need explicit evidence. Failed candidates must remain available locally.

Ruling: the previous 32 inputs were all checked at the raw-reading boundary; full export replay covered the 8 changed pages and 4 exercise/photo controls. The other 24 raw readings were byte-identical. This is not a claim of fresh full inference on all 38 inputs.

Ruling: retain the new entry as experimental. Two false D–E–D ties survive from the native reading and suppress MIDI re-attacks; preserve them as failed controls for the next fix, without changing the full recognition objective.
