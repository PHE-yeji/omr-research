"""Source-observed controls for the layout fallback's concatenated parts."""
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--legacy', action='store_true')
ap.add_argument('--out', type=Path, required=True)
a = ap.parse_args()
a.out.mkdir(exist_ok=False, parents=True)
checks = []
for page, expected in [(2, 8), (4, 11), (7, 8)]:
    case = ROOT/f'round72/homr-first-v1/chishui/page-{page:02}'
    candidate = ROOT/f'round72/lyric-candidates-v1/chishui/page-{page:02}/candidate.musicxml'
    if a.legacy:
        count = len(ET.parse(candidate).getroot().findall('part'))
        audit = {}
    else:
        from source_system_fragments import export_fragments
        audit = export_fragments(case, candidate, a.out/f'page-{page:02}')
        count = len(audit['fragments'])
    checks.append({'control': f'page-{page:02}-distinct-source-parts',
                   'expected': expected, 'observed': count, 'passed': count == expected})
    if not a.legacy:
        for field in ['every_note_rest_owned_once', 'original_measure_nodes_preserved',
                      'all_fragments_schema_valid', 'musical_events_preserved']:
            checks.append({'control': f'page-{page:02}-{field}', 'passed': audit[field]})
if not a.legacy:
    from source_system_fragments import choose_geometry_owner
    c = [{'rhythm': 'note_4', 'image_coordinates': [100, 100]}]
    overlapping = [[{'ys': [90,95,100,105,110], 'unit': 5}],
                   [{'ys': [90,95,100,105,110], 'unit': 5}]]
    checks.append({'control': 'ambiguous-source-part-withheld',
                   'passed': choose_geometry_owner(c, overlapping) is None})
(a.out/'results.json').write_text(json.dumps({'checks': checks,
    'passed': all(c['passed']for c in checks), 'whole_score_correctness_verified': False}, indent=2))
print(json.dumps(checks, indent=2))
assert all(c['passed']for c in checks)
