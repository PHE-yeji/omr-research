"""Inspect beam-supported note identities at cross-staff rhythmic handoffs."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
c=ROOT/'round11/moonlight-independent-test/baseline/page-01';cache=ROOT/'round11/moonlight-independent-test/page-01'
seg=json.loads((cache/'augmented-segmentation.json').read_text());beams=json.loads((cache/'beam-graph.json').read_text())
notes,reject=align(ET.parse(c/'source.musicxml').getroot(),json.loads((c/'tokens.json').read_text()));assert not reject
gray=cv2.imread(str(c/'source.png'),0);ass,contexts=assign(notes,seg,[],gray,2,{1:0},written_index);byhead={a['head_id']:(ni,notes[ni],a)for ni,a in ass.items()}
rows=[]
for b in beams['beams']:
    mapped=[byhead[hi]for a in b['attacks']for hi in a['head_ids']if hi in byhead]
    if not any(n['measure']==12 for ni,n,a in mapped):continue
    row={'beam_id':b['id'],'attack_count':b['attack_count'],'source_x_range':[b['x_start'],b['x_end']],
      'notes':[{'ordinal':ni,**{k:n[k]for k in ['measure','staff','voice','step','alter','octave','onset','duration']},
                'source_head_id':a['head_id'],'head_center':a['head']['center'],'source_staff_index':a['staff_index'],
                'position':n['token']['position'],'rhythm':n['token']['rhythm'],'token_index':n['token']['token_index']}for ni,n,a in mapped]}
    rows.append(row)
out=ROOT/'round12';out.mkdir(exist_ok=True);(out/'moonlight-beam-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
