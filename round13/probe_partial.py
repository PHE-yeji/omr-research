import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from tuplet_digits import detect as digits
c=ROOT/'round12/pathetique-independent-test/baseline/page-01';cache=ROOT/'round12/pathetique-independent-test/page-01';out=ROOT/'round13';out.mkdir(exist_ok=True)
s=json.loads((cache/'augmented-segmentation.json').read_text());b=json.loads((cache/'beam-graph.json').read_text());tt=json.loads((c/'tokens.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
notes,reject=align(ET.parse(c/'source.musicxml').getroot(),tt);assert not reject;a,ctx=assign(notes,s,[],gray,2,{1:0},written_index);byhead={x['head_id']:(i,notes[i],x)for i,x in a.items()}
ds={x['beam_id']:x for x in digits(c/'source.png',b)};rows=[]
for beam in b['beams']:
    mapped=[byhead[h]for attack in beam['attacks']for h in attack['head_ids']if h in byhead]
    if not any(n['measure']in[8,14]for i,n,aa in mapped):continue
    rows.append({'beam_id':beam['id'],'attack_count':beam['attack_count'],'x':[beam['x_start'],beam['x_end']],
      'levels':[x.get('physical_beam_count')for x in beam['attacks']],
      'digit':ds.get(beam['id']),
      'notes':[{**{k:n[k]for k in['part','measure','staff','voice','onset','duration','step','alter','octave']},
       'ordinal':i,'token_index':n['token']['token_index'],'rhythm':n['token']['rhythm'],'position':n['token']['position'],
       'head_id':aa['head_id'],'center':aa['head']['center'],'assignment_margin':aa['assignment_margin']}for i,n,aa in mapped]})
(out/'partial-beams.json').write_text(json.dumps(rows,indent=2))
print(json.dumps([{**r,'digit':None if r['digit']is None else {k:r['digit'][k]for k in ['box','classification']}}for r in rows],indent=2)[:13000])
mi=1;tokens=[]
for vi,voice in enumerate(tt,1):
    for ti,t in enumerate(voice):
        if mi in[8,14]:tokens.append({'part':vi,'measure':mi,'index':ti,**t})
        if 'barline'in t['rhythm']or'repeat'in t['rhythm']:mi+=1
(out/'target-tokens.json').write_text(json.dumps(tokens,indent=2))
print('m14 head C3:',json.dumps([{'ordinal':i,'note':{k:v for k,v in n.items()if k!='node'},'assignment':a.get(i)}for i,n in enumerate(notes)if n['measure']==14 and n['staff']=='2'and n['onset']=='0'],indent=2))
