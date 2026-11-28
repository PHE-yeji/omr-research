"""Manually label previously unseen Op66 windows before classifier execution."""
import hashlib,json,sys
from pathlib import Path
import cv2,numpy as np,torch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'accidental-cnn'))
from experiment import Classifier,CLASSES,crop_head
folder=ROOT/'round5/new-work';selection=json.loads((folder/'selection64.json').read_text())['heads']
labels=['none']*64
for i in [3,8,19,27]:labels[i]='double_sharp'
for i in [6,11,16,23,24,50,56,57]:labels[i]='sharp'
reference={'basis':'Manual enlarged source reading of all 64 blue-marked target heads, before executing the classifier on this work. Signs belonging to a preceding head are not target signs.',
           'work':'Chopin Fantaisie Impromptu Op66','pdf_page':1,'labels':labels,'selection':selection,
           'source_image_sha256':hashlib.sha256((folder/'source.png').read_bytes()).hexdigest(),
           'scope':'64 head windows from one new work, only visible accidental classes; not all pitches or rhythm correctness.'}
(ROOT/'reference/op66-glyph64-manual.json').write_text(json.dumps(reference,indent=2))
frozen=json.loads((folder/'frozen-before-evaluation.json').read_text())
assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256']for e in frozen)
torch.set_num_threads(4);model=Classifier();model.load_state_dict(torch.load(ROOT/'accidental-cnn/experiment3/model.pt',map_location='cpu',weights_only=False)['model']);model.eval()
gray=cv2.imread(str(folder/'source.png'),0)
x=np.stack([crop_head(gray,e['center'],e['unit'])for e in selection])
with torch.inference_mode():pp=model(torch.from_numpy(x[:,None]).float().div(255).neg().add(1)).softmax(1).numpy()
rows=[]
for e,label,p in zip(selection,labels,pp):
    idx=int(np.argmax(p));rows.append({**e,'expected_visible_glyph':label,'predicted_visible_glyph':CLASSES[idx],
                                     'confidence':float(p[idx]),'correct':CLASSES[idx]==label})
result={'new_work':True,'model_frozen_and_unchanged':True,'reference_written_before_predictions':True,
        'correct':sum(e['correct']for e in rows),'total':len(rows),'rows':rows,'whole_score_accuracy':None,
        'scope':reference['scope']}
(folder/'evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
print('FAILURES',[(e['index'],e['expected_visible_glyph'],e['predicted_visible_glyph'],round(e['confidence'],3))for e in rows if not e['correct']])
