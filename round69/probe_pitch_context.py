import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_quantized_clock import value,physical_bars
from source_legacy_header_key import read as key
from source_owned_accidental_exclusion import read as exclude
load=lambda p:json.loads(Path(p).read_text());row=load(R/'round68/op48-recovered-complete-v1/manifest.json')['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);p=load(O/'ordinary-ledger-probe-v1.json')['rows'][0];si=p['staff_index'];cc=p['clef'][1];k=key(g,seg['staffs'][si],cc,seg['heads'],u);rows=[]
for q in p['near']:
 f=q['positive_fits'][0];h={'center':f['shape']['center'],'size':f['shape']['size']};v=value(g,h,seg['staffs'][si],u);rows.append({'id':q['head_id'],'head':h,'value':v})
bars=physical_bars(g,seg['staffs'][si-1],seg['staffs'][si],p['attention'][0],u);left=max([q['x']for q in bars if q['x']<p['attention'][0]-u]);e=exclude(g,rows[0]['head'],seg['staffs'][si],u,left,owned_rows=rows)
(O/'pitch-context-probe-v1.json').write_text(json.dumps({'source_key':k,'values':rows,'bars':bars,'blank_source_accidentals':e},indent=2));print(json.dumps({'key':None if k is None else{k:v for k,v in k.items()if k in ['accepted','fifths']},'values':rows,'left':left,'exclusion':None if e is None else{'accepted':e['accepted'],'maximum':e['largest_supported_glyph_ink_fraction']}},indent=2))
