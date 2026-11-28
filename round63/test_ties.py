import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_chord_clock import plan
from source_recovered_chord_export import apply
from source_temporal_notes import read
O=R/'round63/tie-controls-v1';O.mkdir(exist_ok=False);base=json.loads((R/'round63/page1-plan-v6.json').read_text());args={k:Path(v)for k,v in base['inference_inputs'].items()};candidate=Path(base['candidate']);rows=[]
for name in ['neighbor_same_pitch_tie','retimed_note_existing_tie']:
 root=ET.parse(candidate).getroot();notes=read(root)
 if name=='neighbor_same_pitch_tie':
  candidates=[n for n in notes if n['staff']=='2'and n['voice']=='5'and n['step']=='F'and n['octave']==4 and abs(n['measure']-10)<=1];assert candidates;node=candidates[0]['node']
 else:node=notes[61]['node']
 ET.SubElement(node,'tie',type='start');path=O/(name+'-input.musicxml');ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);expected=10 if name=='neighbor_same_pitch_tie'else 14;ok=not any(q['measure']==expected for q in p['proposals']);rows.append({'name':name,'passed':ok,'proposals':[q['measure']for q in p['proposals']]});print(rows[-1],flush=True);assert ok
p=plan(**args,candidate=candidate);assert p==base;target=O/'final-positive.musicxml';z=apply(p,candidate,target);assert len(z['changes'])==2 and target.read_bytes()==(R/'round63/page1-development-v6.musicxml').read_bytes();rows.append({'name':'final_source_replay_exact_previous_positive','passed':True})
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'records':rows},indent=2))
