"""Export preserved fresh OCR under current role and pixel-proof rules."""
import argparse
import json
from pathlib import Path

from recognize_page import export
from refine_rows import refine
from source_lyrics import ROOT, sha


def main(source, out):
    source, out = Path(source).resolve(), Path(out).resolve()
    records = json.loads((source / 'results.json').read_text(encoding='utf-8'))['pages']
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for row in records:
        folder = f"{row['work']}/page-{row['page']:02}"
        old_export = source / folder / 'export'
        old = json.loads((old_export / 'audit.json').read_text(encoding='utf-8'))
        target = out / folder
        refined = target / 'refined-rows.json'
        changes = refine(Path(old['rows']), refined)
        audit = export(old['case'], old['geometry_dir'], refined, target / 'export')
        result = {'work': row['work'], 'page': row['page'], 'candidate': audit['candidate'],
                  'candidate_sha256': audit['candidate_sha256'], 'lyrics': audit['lyric_nodes'],
                  'review_items': len(audit['review']), 'new_integer_pixel_proofs': len(changes),
                  'all_existing_music_exact': audit['all_existing_music_and_context_exact'],
                  'schema_valid': audit['schema_valid'],
                  'all_imported_clefs_present': not audit['missing_imported_clef_definitions']}
        rows.append(result)
        (out / 'progress.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
        print(json.dumps(result), flush=True)
    result = {'pages': rows, 'pages_count': len(rows), 'lyric_nodes': sum(r['lyrics'] for r in rows),
              'new_integer_pixel_proofs': sum(r['new_integer_pixel_proofs'] for r in rows),
              'fresh_ocr_evidence': str(source), 'historical_candidate_lyrics_read': False,
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False}
    (out / 'results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    main(args.source, args.out)
