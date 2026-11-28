"""Untouched alternate predictions at a fixed bounded pair of sizes."""
import argparse
import dataclasses
import hashlib
import json
from pathlib import Path
import shutil
import sys

from scale_fusion import scale_sizes

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73/copisteria-source/src'))


def read_views(native,out,factor,detector,model):
    from PIL import Image
    from copisteria import read,write
    from copisteria.revise import read_revised
    native=Path(native).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    cache=list(native.glob('source.dets_v7_*.json'))
    if len(cache)!=1:raise ValueError('Native detector resolution is not uniquely recorded')
    native_size=int(cache[0].stem.rsplit('_',1)[1]);sizes=scale_sizes(native_size,factor)
    image=Image.open(native/'source.png').convert('L');source_sha=hashlib.sha256((native/'source.png').read_bytes()).hexdigest();records=[]
    for size in sizes:
        target=out/f'size-{size}';target.mkdir()
        array,scale=detector.prepare(image,size);detections=detector.run_array(array,scale)
        (target/f'source.dets_v7_{size}.json').write_text(json.dumps(detections),encoding='utf8')
        reading=read_revised(detections,image.width,image.height,model,device='cuda',image=image)
        (target/'layout.json').write_text(json.dumps(dataclasses.asdict(reading.layout),default=str),encoding='utf8')
        (target/'source.reading.json').write_text(json.dumps({'tokens':reading.tok,'changes':read.changes(reading)},default=str),encoding='utf8')
        (target/'source.musicxml').write_text(write.write(reading),encoding='utf8')
        shutil.copy2(native/'source.png',target/'source.png')
        records.append(dict(size=size,case=str(target),source_sha256=source_sha,native_size=native_size))
        (out/'views.json').write_text(json.dumps(records,indent=2),encoding='utf8')
    return records


def models():
    import torch
    from copisteria.detect import Detector
    from copisteria import read
    from copisteria.paths import EVIDENCE
    torch.set_num_threads(4);torch.manual_seed(20261111)
    return Detector(device='cuda'),read.load_model(EVIDENCE,'cuda')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native-case',type=Path,required=True)
    p.add_argument('--factor',type=float,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();detector,model=models();print(json.dumps(read_views(a.native_case,a.out,a.factor,detector,model)))
