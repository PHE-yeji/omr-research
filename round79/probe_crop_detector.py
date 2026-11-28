"""Independent source crops; a diagnostic detector run, never an XML patch."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73/copisteria-source/src'))
from copisteria.detect import Detector
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    import torch
    torch.set_num_threads(4)
    out=ROOT/'round79/crop-detector-v1';out.mkdir(exist_ok=False)
    detector=Detector(device='cuda');results=[]
    for i,r in enumerate(load(ROOT/'round79/strong-source-review-v1/inventory.json'),1):
        source=ROOT/f"round72/pages/{r['work']}/page-{r['page']:02}/source.png"
        im=Image.open(source);x,y=r['source_head']['center'];u=r['source_unit']
        box=[max(0,round(x-16*u)),max(0,round(y-8*u)),min(im.width,round(x+16*u)),min(im.height,round(y+8*u))]
        crop=im.crop(box);cropfile=out/f'{i:02}-source.png';crop.save(cropfile)
        views=[]
        for target in [10.6,14.0,18.0]:
            size=round(max(crop.size)*target/u/32)*32
            arr,s=detector.prepare(crop,size)
            detections=detector.run_array(arr,s)
            for d in detections:
                d['source_xyxy']=[v+box[j%2] for j,v in enumerate(d['xyxy'])]
            hits=[d for d in detections if d['cls'].startswith('note_') and
                np.hypot((d['source_xyxy'][0]+d['source_xyxy'][2])/2-x,(d['source_xyxy'][1]+d['source_xyxy'][3])/2-y)<.65*u]
            views.append({'target_staff_space':target,'input_size':size,'detections':detections,'hits':hits})
        result={'review_index':i,**r,'source':str(source),'source_sha256':sha(source),
            'crop':str(cropfile),'crop_sha256':sha(cropfile),'source_crop_box':box,'views':views,
            'reference_used':False,'diagnostic_only':True}
        (out/f'{i:02}.json').write_text(json.dumps(result,indent=2))
        results.append(result)
        print(i,r['work'],r['page'],[(v['target_staff_space'],[(d['cls'],d['conf'])for d in v['hits']])for v in views],flush=True)
    (out/'results.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()
