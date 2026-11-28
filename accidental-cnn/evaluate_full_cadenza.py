"""Frozen-model evaluation over the complete manually read 96-head cadenza."""
import argparse,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np,torch
ROOT=Path(__file__).resolve().parent
from experiment import Classifier,CLASSES,crop_head
ap=argparse.ArgumentParser();ap.add_argument('--model',type=Path,default=ROOT/'experiment3/model.pt');ap.add_argument('--out',type=Path,default=ROOT.parent/'round5/accidental96-evaluation.json');ap.add_argument('--focused',action='store_true');args=ap.parse_args()
if args.focused:
    from focused_experiment import crop_glyph
    crop_head=crop_glyph
torch.set_num_threads(4);model=Classifier();ckpt=torch.load(args.model,map_location='cpu',weights_only=False);model.load_state_dict(ckpt['model']);model.eval()
graph=json.loads((ROOT.parent/'round4/runner-p5-final/liebestraum3-p05/source-events.json').read_text());reference=json.loads((ROOT.parent/'reference/liszt-p5-chromatic-manual.json').read_text())
gray=cv2.imread(str(ROOT.parent.parent/'reuse-validation/runs/liebestraum3-p05/source.png'),0)
entries=[]
for staff,hand in [('1','right'),('2','left')]:
    attacks=sorted([a for a in graph['attacks']if a['staff']==staff],key=lambda a:a['x'])
    for index,(attack,label)in enumerate(zip(attacks,reference[hand]['visible_glyphs'])):
        head=attack['heads'][0];entries.append({'staff':staff,'hand':hand,'index':index,'head_id':head['head_id'],
                                               'center':head['center'],'expected':label,'image':crop_head(gray,head['center'],20.34)})
with torch.inference_mode():prob=model(torch.from_numpy(np.stack([e['image']for e in entries])[:,None]).float().div(255).neg().add(1)).softmax(1).numpy()
rows=[]
for e,p in zip(entries,prob):
    index=int(np.argmax(p));rows.append({k:v for k,v in e.items()if k!='image'}|{'predicted':CLASSES[index],'confidence':float(p[index]),'correct':e['expected']==CLASSES[index],
                                                                          'probabilities':{name:float(value)for name,value in zip(CLASSES,p)}})
result={'model_sha256':hashlib.sha256(args.model.read_bytes()).hexdigest(),'source_images_used_for_training':False,
        'first24_RH_previously_used_for_development':True,'all96_manually_source_read':True,'whole_score_accuracy':None,
        'total':len(rows),'correct':sum(e['correct']for e in rows),'rows':rows}
args.out.parent.mkdir(exist_ok=True,parents=True);args.out.write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2));print('ERRORS',[(e['hand'],e['index'],e['expected'],e['predicted'],round(e['confidence'],3))for e in rows if not e['correct']])
