import json,sys,cv2,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_temporal_notes import read as temporal
from source_paired_clock import physical_bars
from octave_lines import staff_lines
from source_rest_values import read as rests
from source_clock import replay
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round44/entrypoint-final';case=run/'baseline/page-02';folder=run/'page-02';mi=4;g=cv2.imread(str(case/'source.png'),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];tt=load(case/'tokens.json');root=ET.parse(case/'source.musicxml').getroot();nn,rej=align(root,tt);tem=temporal(root)
for n,t in zip(nn,tem):n['clef']=t['clef']
aa,ctx=assign(nn,seg,[],g,2,{1:0},written_index);owned=[a for i,a in aa.items()if nn[i]['measure']==mi];sis=sorted({a['staff_index']for a in owned});xmin=min(a['head']['center'][0]for a in owned);xmax=max(a['head']['center'][0]for a in owned);bb=physical_bars(g,seg['staffs'][sis[0]],seg['staffs'][sis[1]],(xmin+xmax)/2,u);left=max((b for b in bb if b['x']<xmin-.4*u),key=lambda b:b['x']);right=min((b for b in bb if b['x']>xmax+.4*u),key=lambda b:b['x']);mid=(left['x']+right['x'])/2;ys1=staff_lines(seg['staffs'][sis[0]],mid);ys2=staff_lines(seg['staffs'][sis[1]],mid);box=[max(0,round(left['x']-u)),max(0,round(ys1[0]-5*u)),min(g.shape[1],round(right['x']+u)),min(g.shape[0],round(ys2[-1]+5*u))];Image.fromarray(g).crop(tuple(box)).save(OUT/'source22-correct.png');reads=rests(g,[left['x']+.1*u,ys1[0]-3*u,right['x']-.1*u,ys2[-1]+3*u],u);tagged=replay(tt,[]).findall('part/measure')[mi-1];tr=[]
for n in tagged.findall('note'):
 if n.find('rest')is None:continue
 token=n.get('omr-clock-token');tr.append({'token_key':token,'xml':ET.tostring(n,encoding='unicode'),'token':None if token is None else tt[int(token.split(':')[0])-1][int(token.split(':')[1])]})
r={'correct_source_label':22,'page':2,'local_measure':4,'verified_preceding_page_measure_count':18,'staff_indices':sis,'barlines':[left,right],'crop_box':box,'unit':u,'actual_rest_candidates':reads,'baseline_rest_tokens':tr,'image':str(case/'source.png'),'primary':str(case/'source.musicxml'),'tokens':str(case/'tokens.json'),'candidate':str(folder/'source.candidate.musicxml'),'segmentation':str(folder/'augmented-segmentation.json'),'wrong_previous_diagnostic_local_measure':6,'wrong_previous_diagnostic_actual_source_label':24,'round44_source22_not_seen_claim_withdrawn':True,'candidate_not_modified':True};(OUT/'source22-correct-diagnosis.json').write_text(json.dumps(r,indent=2));print('actual accepted rests',[(q['kind'],q['box'])for q in reads if q['accepted']]);print('tokens',[(t['token_key'],t['token']['rhythm'],t['token'].get('image_coordinates'))for t in tr])
