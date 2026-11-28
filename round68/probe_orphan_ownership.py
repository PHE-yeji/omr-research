"""Source-only ownership diagnosis; preserve the failed first prediction."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2

R=Path(__file__).resolve().parents[1];O=R/'round68';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R.parent/'homr')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from source_small_clef_context import build as clefs,at
from source_consensus_ruler_pitch import read as pitch

case=R/'round67/unseen-op48no1/first-inference/baseline/page-05';stage=R/'round67/unseen-op48no1/first-inference/page-05/page-05';load=lambda p:json.loads(Path(p).read_text());g=cv2.imread(str(case/'source.png'),0);seg=load(stage/'augmented-segmentation.json');graph=load(stage/'source-events.json');u=load(stage/'beam-graph.json')['unit'];tt=load(case/'tokens.json');notes,reject=align(ET.parse(case/'source.musicxml').getroot(),tt);assert not reject;assignments,_=assign(notes,seg,graph['octave_spans'],g,2,{1:0},written_index);ctx=clefs(g,seg,tt);rows=[]
for i in [360,361,362,363]:
 n=notes[i];a=assignments.get(i);q={'original_note_order':i,'note':{k:n[k]for k in ['part','measure','staff','voice','onset','duration','step','alter','octave','chord','token']},'assignment':a}
 if a:
  h=a['head'];si=a['staff_index'];fits=shapes(g,h,seg['staffs'][si],u);q['complete_shape_competition']=fits;cp=at(ctx,si,h['center'][0]);q['independent_clef']=cp
  q['positive_shapes_with_stems']=[]
  for f in fits:
   if f['accepted']:
    head={'center':f['center'],'size':f['size']};q['positive_shapes_with_stems'].append({'head':head,'shape':f,'stems':[s for up in [True,False]if(s:=stem(g,head,u,up))is not None],'independent_pitch':pitch(g,head,seg['staffs'][si],cp[0],u,f)if cp else None})
 rows.append(q)
(O/'orphan-source-ownership.json').write_text(json.dumps({'rows':rows,'source_only_no_reference':True,'no_original_file_changed':True},indent=2));print(json.dumps([{'note':q['original_note_order'],'model_pitch':q['note']['step']+str(q['note']['octave']),'assignment':None if q['assignment']is None else{k:q['assignment'].get(k)for k in ['head_id','assignment_ambiguous','margin','reading_order_conflict','head']},'positive_shapes':[{'head':p['head'],'stems':p['stems'],'pitch':p['independent_pitch']['index']if p['independent_pitch']else None}for p in q.get('positive_shapes_with_stems',[])]}for q in rows],indent=2))
