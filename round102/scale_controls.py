"""Alternate detector resolution controls on every earlier input.

Use a nearby 1.5x factor across earlier inputs; round to32 pixels and
cap at4096. The new PDF's fixed3072/native2080 experiment is 96/65,
not exactly1.5. No expected score data is an input.
"""
import dataclasses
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
    out=ROOT/'round102/old-controls32-v1';out.mkdir(exist_ok=False)
    cases=json.loads((ROOT/'round99/current-exports32-v1/results.json').read_text(encoding='utf8'))['pages']
    detector=Detector(device='cuda');model=read.load_model(EVIDENCE,'cuda');records=[]
    for case in cases:
        audit=json.loads(Path(case['candidate']).with_name('audit.json').read_text(encoding='utf8'))
        source=Path(audit['case'])/'source.png';cache=list(source.parent.glob('source.dets_v7_*.json'))
        assert len(cache)==1,cache
        native=int(cache[0].stem.rsplit('_',1)[1]);size=min(4096,round(native*1.5/32)*32)
        dest=out/case['work']/f'page-{case["page"]:02}';dest.mkdir(parents=True)
        start=time.time();print(f'START {case["work"]} {case["page"]} {native}->{size}',flush=True)
        image=Image.open(source).convert('L');arr,scale=detector.prepare(image,size)
        detections=detector.run_array(arr,scale)
        (dest/'detections.json').write_text(json.dumps(detections),encoding='utf8')
        reading=read_revised(detections,image.width,image.height,model,device='cuda',image=image)
        (dest/'layout.json').write_text(json.dumps(dataclasses.asdict(reading.layout),default=str),encoding='utf8')
        (dest/'reading.json').write_text(json.dumps({'tokens':reading.tok,'changes':read.changes(reading)},default=str),encoding='utf8')
        (dest/'source.musicxml').write_text(write.write(reading),encoding='utf8')
        torch.cuda.synchronize()
        record=dict(work=case['work'],page=case['page'],native_size=native,trial_size=size,
            case=audit['case'],native_raw=str(source.parent/'source.musicxml'),
            trial_raw=str(dest/'source.musicxml'),seconds=round(time.time()-start,2),manual_reference_used=False)
        records.append(record)
        (out/'progress.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(record,ensure_ascii=False),flush=True)
    (out/'results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
