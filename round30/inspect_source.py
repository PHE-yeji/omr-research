"""Read-only source diagnostics; no reference used in geometry or value reading."""
import json,sys,collections,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
import cv2
from PIL import Image
from xml_events import analyze
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_polyphonic_clock import read_value
from tuplet_digits import detect
import xml.etree.ElementTree as ET
OUT=ROOT/'round30';OUT.mkdir(exist_ok=True)
RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';FINAL=RUN/'page-05'
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
gray=cv2.imread(str(CASE/'source.png'),0);seg=load(FINAL/'augmented-segmentation.json');b=load(FINAL/'beam-graph.json');graph=load(FINAL/'source-events.json');spans=graph['octave_spans'];notes,reject=align(ET.parse(CASE/'source.musicxml').getroot(),load(CASE/'tokens.json'));assert not reject
aa,_=assign(notes,seg,spans,gray,2,{1:0},written_index);u=b['unit'];rows=[]
for i,n in enumerate(notes):
    if n['measure']>6:continue
    a=aa.get(i);v=read_value(gray,a['head'],seg['staffs'][a['staff_index']],u)if a else None
    rows.append({'ordinal':i,**{k:n[k]for k in ['measure','staff','voice','onset','duration','grace','step','alter','octave']},'type':n['node'].findtext('type'),'dots':len(n['node'].findall('dot')),'token_xy':n['token'].get('image_coordinates'),'token_position':n['token']['position'],'assignment':None if a is None else{key:a.get(key)for key in ['head_id','staff_index','assignment_ambiguous','reading_order_conflict','head']},'source_value':v})
(OUT/'source-notes.json').write_text(json.dumps(rows,indent=2))
attack=load(FINAL/'source-attack-clock-plan.json');groups=[]
for group in attack['source_beams']:
    if group['context'][1]>4:continue
    bb=copy.deepcopy(attack['local_beams']['beams'][group['beam_id']]);mid=(bb['x_start']+bb['x_end'])/2;rr=group['proof']['actual_rails'];outer=(min if group['attacks'][0]['stem_direction']=='up'else max)(rr,key=lambda r:r['slope']*mid+r['intercept']);bb.update(slope=outer['slope'],intercept=outer['intercept']);dd=detect(gray,{'beams':[bb],'unit':u})
    groups.append({'beam_id':group['beam_id'],'context':group['context'],'heads':[[h['head_id'],h['note_ordinal']]for a in group['attacks']for h in a['heads']],'levels':[a['level']for a in group['attacks']],'x':[a['x']for a in group['attacks']],'digit':[{'box':d['box'],'value':d['classification']['value'],'accepted':d['classification']['accepted']}for d in dd]})
(OUT/'source-groups.json').write_text(json.dumps(groups,indent=2))
Image.fromarray(gray).crop((200,370,1300,880)).save(OUT/'source58.png')
for mi in range(1,5):
    rr=[r for r in rows if r['measure']==mi]
    print(json.dumps({'measure':mi,'voices':dict(collections.Counter((r['staff']+':'+r['voice'])for r in rr)),'notes':len(rr),'unassigned':[r['ordinal']for r in rr if r['assignment']is None],'unproved_value':[r['ordinal']for r in rr if r['source_value']is None]}))
print(json.dumps({'source_groups':groups},indent=2))
