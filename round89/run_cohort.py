"""Fresh local OCR for every supplied page; saved raw music/geometry replay."""
import argparse
import hashlib
import json
from pathlib import Path

from recognize_page import export
from extract_lyrics import extract
from source_lyrics import ROOT

load = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for item in load(ROOT / 'round86/native-writer-v2/results.json')['cases']:
        work, page = item['work'], item['page']
        if work.startswith('new-'):
            name = work[4:]
            base = 'round83/homr-right-crop-v1' if name == 'book-photo-right-crop' else 'round83/homr-first-v1'
            geometry = ROOT / base / name / f'page-{page:02}'
        else:
            geometry = ROOT / 'round72/homr-first-v1' / work / f'page-{page:02}'
        target = out / work / f'page-{page:02}'
        target.mkdir(parents=True)
        row = {'work': work, 'page': page, 'completed': False,
               'raw_music_and_geometry_replayed': True, 'fresh_ocr_from_original_image': True}
        try:
            extract(Path(item['case']) / 'source.png', geometry / 'segmentation.json', target / 'source-lyrics')
            result = export(item['case'], geometry, target / 'source-lyrics/rows.json', target / 'export')
            row.update(completed=True, candidate=result['candidate'], candidate_sha256=result['candidate_sha256'],
                       lyrics=result['lyric_nodes'], reviews=len(result['review']),
                       all_music_unchanged=result['all_existing_music_and_context_exact'],
                       schema_valid=True, all_clefs_present=not result['missing_imported_clef_definitions'])
        except Exception:
            import traceback
            row['failure'] = traceback.format_exc()
            (target / 'failure.txt').write_text(row['failure'], encoding='utf-8')
        rows.append(row)
        (out / 'progress.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(row, ensure_ascii=False), flush=True)
    result = {'pages': rows, 'attempted': len(rows), 'completed': sum(r['completed'] for r in rows),
              'lyric_nodes': sum(r.get('lyrics', 0) for r in rows),
              'new_ocr_without_historical_rows': True, 'manual_transcription_used_in_inference': False,
              'full_lyric_accuracy_verified': False, 'whole_score_accuracy_verified': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}, indent=2))
    assert result['completed'] == result['attempted'] == 32


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args().out)
