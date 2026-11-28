"""Read a preserved original page at an explicitly chosen alternate scale."""
import argparse
import dataclasses
import hashlib
import json
import shutil
import sys
from pathlib import Path
from scale_workflow import trial_size

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73/copisteria-source/src'))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-case',required=True,type=Path)
    parser.add_argument('--factor',required=True,type=float)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();case=args.native_case.resolve();out=args.out.resolve()
    caches=list(case.glob('source.dets_v7_*.json'));assert len(caches)==1
    native=int(caches[0].stem.rsplit('_',1)[1]);size=trial_size(native,args.factor)
    out.mkdir(parents=True,exist_ok=False)
    for name in ['source.png','original.png']:shutil.copy2(case/'source.png',out/name)
    import torch
    from PIL import Image
    from copisteria.detect import Detector
    from copisteria import read,write
    from copisteria.revise import read_revised
    from copisteria.paths import EVIDENCE
    torch.set_num_threads(4);torch.manual_seed(20261111)
    image=Image.open(out/'source.png').convert('L');detector=Detector(device='cuda')
    array,scale=detector.prepare(image,size);detections=detector.run_array(array,scale)
    (out/f'source.dets_v7_{size}.json').write_text(json.dumps(detections),encoding='utf8')
    model=read.load_model(EVIDENCE,'cuda')
    reading=read_revised(detections,image.width,image.height,model,device='cuda',image=image)
    (out/'layout.json').write_text(json.dumps(dataclasses.asdict(reading.layout),default=str),encoding='utf8')
    (out/'source.reading.json').write_text(json.dumps({'tokens':reading.tok,'changes':read.changes(reading)},default=str),encoding='utf8')
    (out/'source.musicxml').write_text(write.write(reading),encoding='utf8')
    torch.cuda.synchronize()
    audit=dict(native_case=str(case),native_size=native,alternate_size=size,requested_factor=args.factor,
        source_sha256=hashlib.sha256((out/'source.png').read_bytes()).hexdigest(),
        source_pixels_unchanged=(out/'source.png').read_bytes()==(case/'source.png').read_bytes(),
        manual_reference_used=False,automatic_winner_selection=False,experimental=True)
    (out/'scale-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(audit,ensure_ascii=False))

if __name__=='__main__':main()
