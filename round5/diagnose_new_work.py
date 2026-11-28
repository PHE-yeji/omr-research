"""Coverage diagnostics for a failed new-work cadenza attempt, not accuracy."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
plan=json.loads((ROOT/'round5/frozen-before-rhapsody.json').read_text())
assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256']for e in plan['files'])
rows=[]
for page in [2,5]:
    c=ROOT/'round5/rhapsody-test'/f'page-{page:02d}'
    seg=json.loads((c/'augmented-segmentation.json').read_text());beams=json.loads((c/'beam-graph.json').read_text());events=json.loads((c/'source-events.json').read_text())
    groups=[b for b in beams['beams']if b['attack_count']>=16];overlapping=[]
    for i,a in enumerate(groups):
        aa={h for at in a['attacks']for h in at['head_ids']}
        for b in groups[i+1:]:
            bb={h for at in b['attacks']for h in at['head_ids']};overlap=len(aa&bb)/max(1,min(len(aa),len(bb)))
            if overlap>.65:overlapping.append({'beam_ids':[a['id'],b['id']],'shared_head_fraction':overlap})
    rows.append({'pdf_page':page,'targets':events['targets'],'reconstruction_produced':bool(events['targets']),
                 'detected_staff_count':len(seg['staffs']),'two_staff_system_layout_consistent':len(seg['staffs'])%2==0,
                 'long_beam_candidates':len(groups),'overlapping_beam_pairs':overlapping,
                 'unresolved_requirements':['Current reconstruction only accepts long single beams, but source has multi-beam runs.',
                                            'Single-hand cadenza with sustained other-hand events is not fully reconstructed.']+
                                            ([]if len(seg['staffs'])%2==0 else['Detected odd staff count prevents assuming fixed grand-staff pairing.']),
                 'whole_score_accuracy_verified':False})
assert len(rows)==2 and not any(r['reconstruction_produced']for r in rows)
result={'work':'Liszt Hungarian Rhapsody No2','new_work':True,'code_frozen_before_inference_and_unchanged':True,
        'pages':rows,'new_work_cadenza_improvement_demonstrated':False,'general_goal_complete':False}
(ROOT/'round5/rhapsody2/coverage-failure.json').write_text(json.dumps(result,indent=2))
print(json.dumps({'pages':[(r['pdf_page'],r['detected_staff_count'],r['long_beam_candidates'])for r in rows],
                  'new_work_cadenza_improvement_demonstrated':False},indent=2))
