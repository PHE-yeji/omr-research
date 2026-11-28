import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round36'),str(ROOT/'scripts'),str(ROOT/'rhythm')]
from source_alternating_clock import value,ledger,assign,written_index,align
run=ROOT/'round34/unseen-new-work/first-inference';rows=[]
manifest=json.loads((run/'manifest.json').read_text())
for page in [1,2,3,4]:
    folder=run/f'page-{page:02}';case=run/f'baseline/page-{page:02}';gray=cv2.imread(str(case/'source.png'),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];notes,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject;assigned,_=assign(notes,seg,[],gray,2,{1:0},written_index);mapping=manifest['pages'][page-1]['xml_boundary_measure_map'];offset=[0,18,33,48][page-1]
    for ordinal,n in enumerate(notes):
        label=offset+mapping[str(n['measure'])]
        if label not in [12,13,19,42,43,44,49]:continue
        a=assigned.get(ordinal);v=None;geo=None
        if a:v=value(gray,a['head'],seg['staffs'][a['staff_index']],u);geo=ledger(a['head'],seg['staffs'][a['staff_index']],n['clef'],gray)
        rows.append({'page':page,'label':label,'raw_measure':n['measure'],'ordinal':ordinal,'token':n['token'],'model':{k:n[k]for k in ['staff','voice','step','alter','octave','onset','duration','clef']},'head_assignment':a,'value':v,'geometry':geo})
(ROOT/'round36/unrepaired-source-inventory.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'label':label,'notes':len(r:= [x for x in rows if x['label']==label]),'missing_assignment':[x['token']['token_index']for x in r if x['head_assignment']is None],'ambiguous_assignment':[x['token']['token_index']for x in r if x['head_assignment']and(x['head_assignment']['assignment_ambiguous']or x['head_assignment'].get('reading_order_conflict'))],'unread_values':[(x['token']['token_index'],x['token']['rhythm'])for x in r if x['head_assignment']and not x['value']]}for label in [12,13,19,42,43,44,49]],indent=2))
