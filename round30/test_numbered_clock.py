import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round30'))
from numbered_clock import plan,apply
import cv2,numpy as np
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,default=0);args=ap.parse_args()
OUT=ROOT/f'round30/controls-{args.shard}';OUT.mkdir(exist_ok=True);RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';FINAL=RUN/'page-05';load=lambda p:json.loads(p.read_text())
seg=load(FINAL/'augmented-segmentation.json');beam=load(FINAL/'beam-graph.json');spans=load(FINAL/'source-events.json')['octave_spans'];base=load(ROOT/'round30/numbered-plan.json');image=cv2.imread(str(CASE/'source.png'),0);rows=[]
cases=['erase-first-digit','erase-second-digit','erase-both-digits','erase-beam','erase-real-head','erase-quarter-stem','add-real-unrecognized-head','blank-image','current-pitch-conflict','current-time-conflict','prior-context-conflict','byte-replay']
for name in cases[args.shard::2]:
    folder=OUT/name;folder.mkdir(exist_ok=True);gray=image.copy();ss=copy.deepcopy(seg);source=CASE/'source.musicxml';candidate=FINAL/'source.candidate.musicxml'
    if name.startswith('erase-'):
        numbered=[v for v in base['proposals'][0]['units']if v['digit']]
        if name in ['erase-first-digit','erase-second-digit','erase-both-digits']:
            chosen=numbered if name=='erase-both-digits'else[numbered[0 if name=='erase-first-digit'else 1]]
            for unit in chosen:
                x,y,w,h=unit['digit']['box'];gray[y-2:y+h+2,x-2:x+w+2]=255
        elif name=='erase-beam':
            proof=next(v['beam_proof']for v in base['proposals'][0]['units']if v['staff']=='2');rail=proof['actual_rails'][0];x1=round(rail['x_start']+30);x2=round(rail['x_end']-30);y1=round(rail['slope']*x1+rail['intercept']);y2=round(rail['slope']*x2+rail['intercept']);cv2.line(gray,(x1,y1),(x2,y2),255,20)
        elif name=='erase-real-head':cv2.ellipse(gray,(869,774),(16,11),0,0,360,255,-1)
        elif name=='erase-quarter-stem':
            role=next(r for unit in base['proposals'][0]['units']for r in unit['rows']if r['ordinal']==4);stem=role['proof']['stem'];x=round(stem['x']);a,b=sorted([stem['head_y'],stem['free_y']]);gray[round(a+10):round(b-10),x-4:x+5]=255
    elif name=='add-real-unrecognized-head':
        center=[1000.,880.];cv2.ellipse(gray,tuple(map(int,center)),(12,8),-12,0,360,0,-1);cv2.line(gray,(1010,880),(1010,813),0,3);ss['heads'].append({'center':center,'size':[24.,16.]})
    elif name=='blank-image':gray[:]=255
    if name.startswith('current-')or name=='prior-context-conflict':
        root=ET.parse(candidate);m=root.find('part/measure');n=m.find('note')
        if name=='current-pitch-conflict':n.find('pitch/step').text='C'
        elif name=='current-time-conflict':n.find('duration').text=str(int(n.findtext('duration'))+1)
        else:d=ET.Element('direction');dt=ET.SubElement(d,'direction-type');ET.SubElement(dt,'words').text='retain source expression';m.insert(2,d)
        candidate=folder/'input.musicxml';root.write(candidate,encoding='utf-8')
        p=base
    else:
        path=folder/'source.png';cv2.imwrite(str(path),gray);p=plan(path,source,CASE/'tokens.json',ss,beam,spans)
    output=folder/'candidate.musicxml';a=apply(p,candidate,output);passed=bool(a['changes'])if name=='byte-replay'else not a['changes'];row={'name':name,'proposals':len(p['proposals']),'changes':len(a['changes']),'passed':passed,'review':p['review'],'withheld':a['withheld']};rows.append(row);(folder/'audit.json').write_text(json.dumps(row,indent=2));print(json.dumps({k:v for k,v in row.items()if k not in ['review','withheld']}),flush=True)
result={'rows':rows,'passed':sum(r['passed']for r in rows),'total':len(rows),'all_passed':all(r['passed']for r in rows)};(OUT/'results.json').write_text(json.dumps(result,indent=2));assert result['all_passed']
