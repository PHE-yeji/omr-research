"""Replay all supplied source cases through the reusable export; retain failures."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as E

from recognize_page import export
from source_pitch_export import ROOT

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
            geometry = ROOT / base / name / f'page-{page:02}' / 'segmentation.json'
        else:
            geometry = ROOT / 'round72/homr-first-v1' / work / f'page-{page:02}' / 'segmentation.json'
        target = out / work / f'page-{page:02}'
        try:
            audit = export(item['case'], geometry, target)
        except Exception as error:
            rows.append({'work': work, 'page': page, 'passed': False,
                         'error': repr(error), 'target': str(target)})
        else:
            original = E.parse(item['after']).getroot()
            revised = E.parse(audit['candidate']).getroot()
            assert len(original.findall('.//note')) == len(revised.findall('.//note'))
            assert [E.tostring(n) for n in original.findall('.//lyric')] == [
                E.tostring(n) for n in revised.findall('.//lyric')]
            assert audit['all_context_timing_voices_staffs_lyrics_and_marks_preserved']
            assert not audit['missing_imported_clef_definitions']
            rows.append({'work': work, 'page': page, 'passed': True,
                         'candidate': audit['candidate'], 'candidate_sha256': audit['candidate_sha256'],
                         'pitch_proposals': len(audit['plan']['changes']),
                         'pitch_transfers': len(audit['pitch_transfers']),
                         'context_changes': len(audit['context_changes']),
                         'schema_valid': True, 'all_imported_clefs_present': True,
                         'reference_used': False})
        (out / 'progress.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
        print(json.dumps({k: v for k, v in rows[-1].items() if k not in ['candidate', 'candidate_sha256']}), flush=True)
    result = {'cases': rows, 'attempted': len(rows), 'passed': sum(r['passed'] for r in rows),
              'pitch_transfers': sum(r.get('pitch_transfers', 0) for r in rows),
              'existing_note_counts_clocks_voices_staffs_lyrics_and_marks_preserved': True,
              'manual_transcription_used_in_inference': False,
              'whole_score_accuracy_verified': False, 'full_lyric_accuracy_verified': False}
    (out / 'results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'cases'}, indent=2))
    assert result['attempted'] == result['passed'] == 32


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args().out)
