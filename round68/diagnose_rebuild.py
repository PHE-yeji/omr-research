import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_assignment import assign
from score_mapping import align
from repair_octave import written_index
load=lambda p:json.loads(Path(p).read_text())
case=R/'round67/unseen-op48no1/first-inference/baseline/page-05';out=R/'round68/page05-rebuild-v1';seg=load(out/'augmented-segmentation.json');g=load(out/'source-events.json');notes,_=align(ET.parse(case/'source.musicxml').getroot(),load(case/'tokens.json'));aa,_=assign(notes,seg,g['octave_spans'],cv2.imread(str(case/'source.png'),0),2,{1:0},written_index)
print('assignments',json.dumps([{'note':i,'pitch':n['step']+str(n['octave']),'point':n['token']['image_coordinates'],'assignment':{k:aa[i].get(k) for k in ['head_id','head','staff_index','assignment_ambiguous','reading_order_conflict']}if i in aa else None}for i,n in enumerate(notes)if 357<=i<=366],indent=2))
for b in load(out/'beam-graph.json')['beams']:
 a=[a for a in b['attacks']if any(400<seg['heads'][h]['center'][0]<600 and 2280<seg['heads'][h]['center'][1]<2365 for h in a['head_ids'])]
 if a:print('beam',json.dumps({'id':b['id'],'count':b['attack_count'],'span':[b['x_start'],b['x_end']],'attacks':[{'x':a['stem_x'],'count':a['physical_beam_count'],'heads':[seg['heads'][h]['center']for h in a['head_ids']],'notes':[i for i,p in aa.items()if p['head_id']in a['head_ids']]}for a in b['attacks']]},indent=2))
print('selected',json.dumps([{'x':a['x'],'staff':a['staff'],'heads':[h['step']+str(h['octave']) for h in a['heads']]}for a in g['attacks']if a['measure']==7 and a['staff']=='2']))
print('preserved',json.dumps([{'note':e['source_note_order'],'chord':e['source_chord_group'],'point':e['token']['image_coordinates']}for e in g['extra_events']if e['kind']=='preserved_note'and e['token']['measure']==7]))
