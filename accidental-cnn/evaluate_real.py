"""Evaluate on manually read visible glyphs, not inferred pitch alterations."""
import argparse,json,sys
from pathlib import Path
import cv2,numpy as np,torch
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from experiment import Classifier,CLASSES,crop_head
RESEARCH=ROOT.parent.parent
ap=argparse.ArgumentParser();ap.add_argument('--model',type=Path,default=ROOT/'experiment1/model.pt');ap.add_argument('--out',type=Path,default=ROOT/'experiment1/real-evaluation.json');ap.add_argument('--focused',action='store_true');args=ap.parse_args()
if args.focused:
    from focused_experiment import crop_glyph
    crop_head=crop_glyph
torch.set_num_threads(4);checkpoint=torch.load(args.model,map_location='cpu',weights_only=False)
model=Classifier();model.load_state_dict(checkpoint['model']);model.eval()
examples=[]
p5_labels=['natural','none','flat','flat','natural','none','flat','natural','natural','flat','natural','none',
           'flat','flat','natural','none','flat','flat','natural','flat','sharp','natural','natural','flat']
graph=json.loads((ROOT.parent/'round4/runner-p5-final/liebestraum3-p05/source-events.json').read_text())
gray=cv2.imread(str(RESEARCH/'reuse-validation/runs/liebestraum3-p05/source.png'),0)
attacks=sorted([a for a in graph['attacks']if a['staff']=='1'],key=lambda a:a['x'])[:len(p5_labels)]
for index,(attack,label)in enumerate(zip(attacks,p5_labels)):
    h=attack['heads'][0];examples.append({'case':'liebestraum3-p05','source_group_index':index,'head_id':h['head_id'],
                                        'center':h['center'],'expected_visible_glyph':label,'image':crop_head(gray,h['center'],20.34)})
# All classified F-flat symbols were visually inspected on the actual p2
# source; remaining beamed heads in this passage have no printed accidental.
p2=json.loads((ROOT.parent/'rhythm/liszt-p2-source-events.json').read_text())
gray=cv2.imread(str(RESEARCH/'reuse-validation/runs/liebestraum3-p02/source.png'),0)
for attack in p2['attacks']:
    for h in attack['heads']:
        label='flat'if 'accidental_glyph'in h else'none'
        examples.append({'case':'liebestraum3-p02','source_group_index':attack['attack_index'],'head_id':h['head_id'],
                         'center':h['center'],'expected_visible_glyph':label,'image':crop_head(gray,h['center'],20.34)})
x=torch.from_numpy(np.stack([e['image']for e in examples])[:,None]).float().div(255).neg().add(1)
with torch.inference_mode():prob=model(x).softmax(1).numpy()
rows=[]
for e,p in zip(examples,prob):
    pred=int(np.argmax(p));row={k:v for k,v in e.items()if k!='image'}
    row.update(predicted_visible_glyph=CLASSES[pred],confidence=float(p[pred]),correct=CLASSES[pred]==e['expected_visible_glyph'],
               probabilities={name:float(value)for name,value in zip(CLASSES,p)})
    rows.append(row)
out={'source_real_images_used_for_training':False,'scope':'216 selected real head-centered accidental windows from two already examined pages; not a whole-score accuracy claim or new-work benchmark.',
     'reference_revision':'Actual source re-read: p5 RH indices5/16/19 corrected to none/flat/flat; prior labels and results retained under reference-correction.',
     'examples':len(rows),'correct':sum(e['correct']for e in rows),'cases':{},'rows':rows}
for case in sorted({e['case']for e in rows}):
    selected=[e for e in rows if e['case']==case];out['cases'][case]={'examples':len(selected),'correct':sum(e['correct']for e in selected)}
args.out.parent.mkdir(exist_ok=True,parents=True);args.out.write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items()if k!='rows'},indent=2));print('FAILURES',json.dumps([{k:v for k,v in e.items()if k!='probabilities'}for e in rows if not e['correct']],indent=2))
