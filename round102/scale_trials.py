"""Diagnostic only: fixed alternate detector scales on every page of a new PDF.

No source text layer, manual transcription, expected count or failed measure
is supplied to the detector or evidence reader. Results do not replace the
current candidates; scale fusion remains unimplemented.
"""
import dataclasses
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73/copisteria-source/src'))

def main():
    import torch
    from PIL import Image
    from copisteria.detect import Detector
    from copisteria import read,write
    from copisteria.revise import read_revised
    from copisteria.paths import EVIDENCE
    torch.set_num_threads(4);torch.manual_seed(20261111)
    out=ROOT/'round102/scale-trials-v1';out.mkdir(exist_ok=False)
    detector=Detector(device='cuda');model=read.load_model(EVIDENCE,'cuda')
    records=[]
    for size in [2560,3072]:
        for page in range(1,7):
            source=ROOT/'round100/pages'/f'page-{page:02}'/'source.png'
            destination=out/f'scale-{size}'/f'page-{page:02}';destination.mkdir(parents=True)
            start=time.time();print(f'START scale={size} page={page}',flush=True)
            image=Image.open(source).convert('L')
            arr,scale=detector.prepare(image,size)
            detections=detector.run_array(arr,scale)
            (destination/'detections.json').write_text(json.dumps(detections),encoding='utf8')
            reading=read_revised(detections,image.width,image.height,model,device='cuda',image=image)
            (destination/'layout.json').write_text(json.dumps(dataclasses.asdict(reading.layout),default=str),encoding='utf8')
            (destination/'reading.json').write_text(json.dumps({'tokens':reading.tok,'changes':read.changes(reading)},default=str),encoding='utf8')
            (destination/'source.musicxml').write_text(write.write(reading),encoding='utf8')
            torch.cuda.synchronize()
            result=dict(page=page,size=size,seconds=round(time.time()-start,2),detections=len(detections),
                source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                candidate=str(destination/'source.musicxml'),manual_reference_used=False)
            records.append(result)
            (out/'progress.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
            print(json.dumps(result,ensure_ascii=False),flush=True)
    (out/'results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
