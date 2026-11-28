import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round64'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_recovered_chord_clock import plan
from source_temporal_notes import read
O=R/'round64/pitch-guard-controls-v1';O.mkdir(exist_ok=False);base=json.loads((R/'round64/page1-plan-v1.json').read_text());args={k:Path(v)for k,v in base['inference_inputs'].items()};candidate=Path(base['candidate']);rows=[]
for name,index,tag,value in [('changed_retained_alter',16,'pitch/alter','0'),('changed_retained_pitch',16,'pitch/step','G'),('existing_tie_on_retimed_note',16,'tie',None)]:
 root=ET.parse(candidate).getroot();n=read(root)[index]['node']
 if tag=='tie':ET.SubElement(n,'tie',type='start')
 else:n.find(tag).text=value
 path=O/(name+'-input.musicxml');ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);ok=not any(q['measure']==6 for q in p['proposals']);rows.append({'name':name,'passed':ok,'proposals':[q['measure']for q in p['proposals']]});(O/'progress.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True);assert ok,name
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'records':rows},indent=2))
