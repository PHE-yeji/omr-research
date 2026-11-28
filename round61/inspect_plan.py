import json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];p=json.loads((R/'round61/page1-joint-plan-v2.json').read_text())
for q in p['proposals']:
 print('measure',q['measure'],'solutions',len(q['joint_source_clock_proof']['solutions']),'unique',q['joint_source_clock_proof']['distinct_clock_projections'])
 print('regular',[(r['ordinal'],r['source_note']['onset'],r['onset'],r['source_note']['voice'],r['voice'])for r in q['source_rows']if (r['source_note']['onset'],r['source_note']['voice'])!=(r['onset'],r['voice'])])
 print('graces',[(g['ordinal'],g['source_note']['onset'],g['onset'],g['source_note']['voice'],g['voice'],g['stem'],g['anchor_ordinal'])for g in q['source_graces']])
 print('rests',q['source_rest_targets'])
 print('attacks',[(a['id'],a['staff'],round(a['column_x'],1),a['duration'],a['heads'])for s in q['joint_source_clock_proof']['solutions'][0]['streams']for a in s])
if (R/'round61/development-clock-diagnosis-v1.json').exists():
 print('clockrows',json.loads((R/'round61/development-clock-diagnosis-v1.json').read_text())['rows'])
