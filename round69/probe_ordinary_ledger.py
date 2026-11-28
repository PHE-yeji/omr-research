"""Source-only pitch/ownership diagnosis of ordinary ledger heads."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from score_mapping import align
from octave_lines import staff_lines
from source_consensus_staff_shapes import read as shapes
from source_consensus_ruler_pitch import read as pitch
from source_extended_stem import stem
from source_small_clef_context import build as clefs,at
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();freeze=load(R/'round68/assembly-stack-frozen-v1.json');assert all(sha(q['path'])==q['sha256']for q in freeze)
m=load(R/'round68/op48-recovered-complete-v1/manifest.json');row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);tt=load(case/'tokens.json');notes,reject=align(ET.parse(case/'source.musicxml').getroot(),tt);assert not reject;ctx=clefs(g,seg,tt);rows=[]
for ni in [60,67]:
 n=notes[ni];x,y=n['token']['image_coordinates'];sis=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];si=min(sis,key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],x))-y));cp=at(ctx,si,x);near=[]
 for hi,h in enumerate(seg['heads']):
  if abs(h['center'][0]-x)>u or abs(h['center'][1]-y)>5*u:continue
  fits=shapes(g,h,seg['staffs'][si],u);rr=[]
  for f in fits:
   if not f['accepted']:continue
   hh={'center':f['center'],'size':f['size']};rr.append({'shape':f,'pitch':pitch(g,hh,seg['staffs'][si],cp[0],u,f)if cp else None,'stems':[s for up in [True,False]if(s:=stem(g,hh,u,up))is not None]})
  near.append({'head_id':hi,'head':h,'positive_fits':rr})
 rows.append({'ordinal':ni,'model':{k:n[k]for k in ['measure','staff','step','alter','octave','onset','duration','chord','voice','clef']},'attention':[x,y],'staff_index':si,'clef':cp,'near':near})
(O/'ordinary-ledger-probe-v1.json').write_text(json.dumps({'rows':rows,'reference_used':False},indent=2));print(json.dumps([{'ordinal':q['ordinal'],'model':q['model'],'attention':q['attention'],'staff':q['staff_index'],'clef':q['clef'],'near':[{'id':h['head_id'],'center':h['head']['center'],'size':h['head']['size'],'positive':[{'center':f['shape']['center'],'kind':f['shape']['kind'],'index':f['pitch']['index']if f['pitch']else None,'stems':f['stems']}for f in h['positive_fits']]}for h in q['near']]}for q in rows],indent=2))
