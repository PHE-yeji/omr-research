"""Source-only physical values and decoder ownership; no reference import."""
import json, sys, time
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'experimental'), str(ROOT/'rhythm'), str(ROOT/'scripts'), str(ROOT/'round9')]
from lxml import etree
from score_mapping import align
from source_temporal_notes import read
from source_assignment import assign
from repair_octave import written_index
from source_competing_staff_shapes import read as shapes
from source_mixed_lobes import fit
from source_stem_role_values import read as values
from source_shared_clock import source_dots
from source_small_clef_context import build as clefs, at
from source_ruler_pitch_v2 import read as pitch
from octave_lines import staff_lines
from source_extended_stem import stem

OUT = ROOT/'round59'
OUT.mkdir(exist_ok=True)
manifest = json.loads((ROOT/'round58/actual-complete-schumann/manifest.json').read_text())
rows = []
for page in manifest['pages']:
    start = time.time()
    case = Path(page['case'])
    stage = Path(page['candidate_before_complete_lane']).parent
    seg = json.loads((stage/'augmented-segmentation.json').read_text())
    unit = json.loads((stage/'beam-graph.json').read_text())['unit']
    tokens = json.loads((case/'tokens.json').read_text())
    gray = cv2.imread(str(case/'source.png'), 0)
    notes, reject = align(etree.parse(str(case/'source.musicxml')).getroot(), tokens)
    assert not reject
    timed = read(etree.parse(str(case/'source.musicxml')).getroot())
    for n, t in zip(notes, timed): n['clef'] = t['clef']
    owned, _ = assign(notes, seg, [], gray, 2, {1:0}, written_index)
    context = clefs(gray, seg, tokens)
    records = []
    for i,n in enumerate(notes):
        a = owned.get(i)
        if a is None: continue
        head, si = a['head'], a['staff_index']
        ss = shapes(gray, head, seg['staffs'][si], unit)
        accepted = [p for p in ss if p['accepted'] and np.hypot(*(np.array(p['center'])-head['center'])) < .35*unit]
        v = values(gray, head, seg['staffs'][si], unit) if len(accepted)==1 and accepted[0]['kind']=='filled' else []
        cp = at(context, si, head['center'][0])
        geo = None if cp is None or len(accepted)!=1 else pitch(gray, head, seg['staffs'][si], cp[0], unit, accepted[0])
        records.append({'ordinal':i,'measure':n['measure'],'voice':n['voice'],'staff':n['staff'],
                        'pitch':[n['step'],n['alter'],n['octave']], 'model_type':n['node'].findtext('type'),
                        'model_dots':len(n['node'].findall('dot')), 'model_grace':n['grace'],
                        'head_id':a['head_id'],'head':head,'staff_index':si,
                        'assignment_margin':a['assignment_margin'],'assignment_ambiguous':a['assignment_ambiguous'],
                        'reading_order_conflict':a.get('reading_order_conflict',False),
                        'shape_candidates':ss,'values':v,'geometry':geo,'source_dots':source_dots(gray,head,unit)})
    summary={'page':page['page'],'case':str(case),'stage':str(stage),'unit':unit,'rows':records,
             'seconds':time.time()-start,'reference_used':False,'candidate_not_modified':True}
    (OUT/f'page{page["page"]}-source-values-v1.json').write_text(json.dumps(summary,indent=2))
    conflicts=[{k:r[k] for k in ['ordinal','measure','voice','pitch','model_type','model_dots','head_id','assignment_ambiguous','reading_order_conflict']} |
               {'physical_values':[(v['type'],v['dots']) for v in r['values']]} for r in records
               if r['values'] and [(v['type'],v['dots']) for v in r['values']] != [(r['model_type'],r['model_dots'])]]
    print(json.dumps({'page':page['page'],'seconds':summary['seconds'],'conflicts':conflicts},indent=2),flush=True)
