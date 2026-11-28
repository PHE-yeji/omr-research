import argparse,json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')];ap=argparse.ArgumentParser();ap.add_argument('--legacy',action='store_true');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
if a.legacy:from source_legacy_header_key import read
else:from source_complete_header_key import read
load=lambda p:json.loads(Path(p).read_text());row=load(R/'round68/op48-recovered-complete-v1/manifest.json')['pages'][0];stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];g=cv2.imread(str(Path(row['case'])/'source.png'),0);cp=load(O/'accidental-lane-probe-v1.json')['source_clef'][1];staff=seg['staffs'][6];p=read(g,staff,cp,seg['heads'],u);(a.out/'positive.json').write_text(json.dumps(p,indent=2));assert p is not None and p['accepted']and p['fifths']==-3,'Three whole printed flats must be read without clipping the middle sign';print('source key accepted -3',flush=True)
if a.legacy:raise AssertionError('Legacy unexpectedly passed')
rows=[]
for i,s in enumerate(p['source_glyphs']):
 im=g.copy();x,y,w,h=s['box'];cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1);q=read(im,staff,cp,seg['heads'],u);ok=q is None or not q['accepted']or q['fifths']!=-3;rows.append({'erased_symbol':i,'rejected_original_key':ok});assert ok
(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':4,'records':rows},indent=2))
