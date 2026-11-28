"""A damaged source key must never cause an inserted grace to change alter."""
import argparse,json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'round69'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_missing_grace_numbered import plan
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());p=load(O/'grace-export-controls-v1/plan.json');inputs={k:Path(v)for k,v in p['inference_inputs'].items()};g=cv2.imread(str(inputs['image']),0);rows=[]
for i,sign in enumerate(p['proposals'][0]['source_key']['source_glyphs']):
 im=g.copy();x,y,w,h=sign['box'];cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1);image=a.out/f'erased-key-{i}.png';cv2.imwrite(str(image),im);q=plan(**{**inputs,'image':image,'candidate':Path(p['candidate'])});ok=not q['proposals'];rows.append({'erased_key_symbol':i,'passed':ok,'inserted_pitches':[i['pitch']for v in q['proposals']for i in v['insertions']],'review':q['review']});(a.out/'progress.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True);assert ok,'Damaged key must not permit incorrect extra grace pitch'
(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'rows':rows},indent=2))
