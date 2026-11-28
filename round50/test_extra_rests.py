import json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round50/rest-veto-controls';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round50'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_complete_lane import plan
load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/'round50/lane-plan-v3.json');g=cv2.imread(base['source_inputs'][0]['path'],0);case=ROOT/'round48/actual-page1-development/baseline/page-01';folder=ROOT/'round48/entrypoint-page1-development/page-01';seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];records=[]
for kind,code in [('quarter',0xe4e5),('eighth',0xe4e6)]:
    im=Image.fromarray(g);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));box=font.getbbox(chr(code),anchor='ls');ImageDraw.Draw(im).text((855-(box[0]+box[2])/2,593-(box[1]+box[3])/2),chr(code),font=font,fill=0,anchor='ls');path=OUT/(kind+'.png');cv2.imwrite(str(path),np.asarray(im));result=plan(path,case/'source.musicxml',case/'tokens.json',seg,u,Path(base['candidate']));(OUT/(kind+'.json')).write_text(json.dumps(result,indent=2));passed=not any(p['measure']==2 and p['voice']=='1'for p in result['proposals']);records.append({'name':kind,'passed':passed,'review':result['review']});print(kind,passed,flush=True);assert passed
(OUT/'results.json').write_text(json.dumps({'passed':len(records),'total':len(records),'all_passed':True,'records':records},indent=2))
