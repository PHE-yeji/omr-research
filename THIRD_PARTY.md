# Source provenance

- Copisteria: `https://github.com/KobiMusic/copisteria`, pinned as a Git submodule at `round73/copisteria-source`. Its own Apache-2.0 LICENSE and NOTICE apply. Models are external.
- HOMR: `https://github.com/liebharc/homr`, external sibling checkout used by the geometry extractor. Exact local revision is recorded in `project-records/dependencies.json`; its upstream license applies.
- Audiveris: `https://github.com/Audiveris/audiveris`, external checkout. The local empty-run-table change is preserved as a patch plus its regression test under `patches/audiveris`; the upstream AGPL license is included. It is not automatically applied to the Python pipeline.
- The historical research includes adapters for other model, OCR and renderer implementations. Their source locations and original licenses remain authoritative; this repository does not redistribute model weights, fonts or private scores.

The repository has not assigned a new blanket license to all research code. Upstream material retains its original license. Public availability is not a claim that all dependencies or score data can be redistributed under one license.
