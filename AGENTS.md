# OMR research collaboration

- This repository is the user's Git-managed OMR research project. Commit and push completed improvements with their tests and evidence; the user has explicitly requested this ongoing workflow.
- Use `codex/<topic>` branches for new changes. Keep `main` as a tested baseline. Use pull requests to review experiments before promoting them.
- Stable image entry: `round101/recognize_page.py`. Alternate-resolution experiment: `round102/recognize_page.py`, with an explicit factor. Higher resolution has a verified accidental regression and is not the default.
- Source-supported local append experiment: `round103/recognize_page.py`, with an explicit factor. It preserves native symbols/tokens and recovers missed heads. Known D–E–D slur/tie confusion still produces two missing MIDI re-attacks; do not promote it as fully correct playback. See `project-records/round103-results.md`.
- Round104 (`round104/recognize_page.py`) fixes that D–E–D tie/slur failure in a new source-proved reading while preserving raw predictions. Source 24/24 slurs and 125/125 expected MIDI attacks verified; full piano/global timing still open. Next source issue: actual opening F4 is misread as an initial G2 because of genuine internal clef changes (new PDF source m18/19). See `project-records/round104-results.md`.
- Round105 (`round105/recognize_page.py`) repairs those opening/carry clef values and the same issue on one older score, with 17 source/MIDI pitch fields verified. Fonts require `python tools/fetch_clef_fonts.py`. Native page3 size2112 times96/65 rounds to3104; the earlier fixed3072 experiment is different. Fresh and cached whole piano XML are not identical; alternate-scale missing heads/rhythm remain unresolved. See `project-records/round105-results.md`.
- Preserve sealed historical rounds, first predictions, failures, model outputs and logs. Add new rounds/output directories instead of overwriting old evidence.
- Never infer musical accuracy from MusicXML validity, import success, note counts or CI success. Keep partial verification and full-score acceptance distinct.
- Manual references are evaluation-only. Do not feed expected pitches, counts, lyrics or source-specific answers into inference or candidate selection.
- Preserve free cadenza notation when the source has no fixed ratio; do not invent fixed performance timing.
- This remote is public. Do not commit private scores, screenshots, OCR caches, model weights, credentials, WeChat paths or generated score exports. Use synthetic/publicly licensed fixtures for portable tests.
- Before each push: inspect the diff and staged paths, run `python tools/check_repository.py` and appropriate unit tests. Full local regression requires the original local data and GPU environment; do not claim GitHub Actions runs it.
- Keep source provenance, upstream pins and validation limitations in project records. Do not modify global memory unless the user asks.
