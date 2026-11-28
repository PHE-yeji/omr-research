import copy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_anchored_partial_clock import derive
O=R/'round63/partial-clock-controls-v1';O.mkdir(exist_ok=False);records=[];u=19.044166359955852;p=json.loads((R/'round63/page1-inventory-v1.json').read_text());c=next(c for c in p['candidates']if c['staff_indices']==[0,1]and c['barlines'][0]['x']==1405)
def record(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
q=derive(c,u);record('actual_complete_lower_staff_anchors_late_upper_entry',q['accepted']and q['partial_staff_anchored']and {s['length']for s in q['solutions']}=={'3'}and all(s['initial_unprinted_silence']=='1'for s in q['solutions']))
record('persisted_source_clock_roundtrip',json.loads(json.dumps(q))==q)
pp=copy.deepcopy(c)
for a in pp['attacks']:a['onset']='999';a['voice']='wrong'
z=derive(pp,u);record('decoder_clock_does_not_determine_projection',z['accepted']and [s['clock_projection']for s in z['solutions']]==[s['clock_projection']for s in q['solutions']])
pp=copy.deepcopy(c);pp['attacks'].reverse();record('source_input_order_independent',derive(pp,u)==q)
pp=copy.deepcopy(c)
for a in pp['attacks']:
 if a['staff']=='1':a['column_x']+=.9*u
record('no_source_simultaneous_anchor_refuses',not derive(pp,u)['accepted'])
pp=copy.deepcopy(c)
for a in pp['attacks']:
 if a['heads']==['h194']:a['column_x']=next(b['column_x']for b in pp['attacks']if b['heads']==['h191'])
record('simultaneous_heads_cannot_be_sequential_partial_stream',not derive(pp,u)['accepted'])
pp=copy.deepcopy(c);pp['source_rails']=[{'source_role_ids':['h191','h216']}];record('beam_cannot_cross_source_streams',not derive(pp,u)['accepted'])
pp=copy.deepcopy(c)
for r in pp['rows']:
 if r['id']=='h194':r['value']['stem']['direction']='down'
record('mixed_stem_partial_sequence_refuses',not derive(pp,u)['accepted'])
pp=copy.deepcopy(c)
for a in pp['attacks']:
 if a['staff']=='1':a['duration']='2'
record('partial_stream_cannot_overrun_anchored_bar',not derive(pp,u)['accepted'])
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
