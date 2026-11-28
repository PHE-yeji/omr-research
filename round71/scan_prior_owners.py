"""Apply only the new source-owner veto to frozen prior accidental plans.

This is a source-plan compatibility scan, not a full accuracy regression.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'round71'), str(ROOT/'experimental'), str(ROOT/'rhythm'), str(ROOT/'scripts')]
from source_accidental_owner import filter_plan
from source_small_clef_context import templates

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(Path(p).read_text())
out = ROOT/'round71/prior-owner-scan-v1'
out.mkdir(exist_ok=False)
manifests = {
    'satie':ROOT/'round70/satie-entrypoint-v3/manifest.json',
    'schumann':ROOT/'round65/cached-complete-schumann/manifest.json',
    'mendelssohn':ROOT/'round65/cached-complete-mendelssohn/manifest.json',
    'op48':ROOT/'round68/op48-recovered-complete-v1/manifest.json',
}
rows = []
for work, manifest in manifests.items():
    for page in load(manifest)['pages']:
        case = Path(page['case'])
        stage = Path(page['candidate_before_complete_lane']).parent
        audit_path = stage/'source.candidate.source-accidentals-audit.json'
        original = load(audit_path)
        seg_path = stage/'augmented-segmentation.json'
        paths = [case/'source.png', case/'source.musicxml', case/'tokens.json', seg_path, audit_path]
        before = {str(p):sha(p) for p in paths}
        filtered, audit = filter_plan(cv2.imread(str(case/'source.png'), 0),
                                      load(seg_path), load(case/'tokens.json'), original)
        assert before == {str(p):sha(p) for p in paths}
        row = {'work':work, 'page':page['page'], 'original_changes':len(original['changes']),
               'remaining_changes':len(filtered['changes']),
               'exact_legacy_change_list_preserved':filtered['changes']==original['changes'],
               'vetoed_note_ordinals':audit['vetoed_note_ordinals'], 'all_input_bytes_unchanged':True}
        (out/f'{work}-{page["page"]:02}.json').write_text(json.dumps(audit, indent=2))
        rows.append(row)
        (out/'progress.json').write_text(json.dumps(rows, indent=2))
        print(json.dumps(row), flush=True)
        templates.cache_clear()
(out/'results.json').write_text(json.dumps({'pages':rows, 'not_full_accuracy_regression':True,
                                          'general_goal_complete':False}, indent=2))
