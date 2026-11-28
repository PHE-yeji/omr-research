"""Apply the unchanged pixel meter reader to prior unrelated page inputs."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'rhythm'))
from source_meter_glyphs import detect
OUT=ROOT/'round16/other-score-meters';OUT.mkdir(exist_ok=True)
rows=json.loads((ROOT/'round15/prior-regression/results.json').read_text());results=[]
for name in ['schubert','mozart-frozen','moonlight','pathetique-frozen']:
    row=next(r for r in rows if r['case']==name);c=Path(row['source_baseline']);s=json.loads((c/'segmentation.json').read_text());im=cv2.imread(str(c/'source.png'),0)
    r=detect(im,s);tokens=json.loads((c/'tokens.json').read_text());model=[t['rhythm']for v in tokens for t in v if t['rhythm'].startswith('timeSignature')]
    accepted=[{'staff_index':v['staff_index'],'numerator':v['numerator'],'denominator':v['denominator'],'x':v['x']}for v in r['accepted']]
    result={'case':name,'source':str(c/'source.png'),'source_sha256':hashlib.sha256((c/'source.png').read_bytes()).hexdigest(),'accepted':accepted,'model_tokens':model,'review':len(r['review']),'new_unseen_score':False,'whole_page_accuracy_claimed':False}
    (OUT/(name+'.json')).write_text(json.dumps(r,indent=2));results.append(result);print(json.dumps(result),flush=True)
(OUT/'results.json').write_text(json.dumps(results,indent=2))
