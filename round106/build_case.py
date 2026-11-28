"""Build an owning native reading plus fused absent heads with complete input hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from xml.etree import ElementTree as E

from scale_fusion import fuse

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(native,view_manifest,geometry,out):
    native,view_manifest,geometry,out=[Path(p).resolve()for p in [native,view_manifest,geometry,out]]
    if out.exists():raise ValueError('Use a new case directory')
    digest=sha(native/'source.png');meta=geometry/'geometry-audit.json'
    if meta.exists():
        ga=load(meta)
        if ga.get('image_sha256')!=digest:raise ValueError('Independent geometry source differs')
        if ga.get('segmentation_sha256')and ga['segmentation_sha256']!=sha(geometry/'segmentation.json'):
            raise ValueError('Independent geometry was modified')
    elif not(geometry/'source.png').exists()or sha(geometry/'source.png')!=digest:
        raise ValueError('Historical geometry requires identical retained source image')
    inputs=[native/p for p in ['source.png','layout.json','source.reading.json','source.musicxml']]
    inputs.extend([view_manifest,geometry/'segmentation.json',meta if meta.exists()else geometry/'source.png'])
    views=[]
    for v in load(view_manifest):
        path=Path(v['case'])
        if v.get('source_sha256')!=digest or sha(path/'source.png')!=digest:
            raise ValueError('Alternate prediction is from different source pixels')
        views.append(dict(size=v['size'],layout=load(path/'layout.json'),tokens=load(path/'source.reading.json')['tokens']))
        inputs.extend(path/p for p in ['source.png','layout.json','source.reading.json','source.musicxml'])
    from PIL import Image
    import numpy as np
    with Image.open(native/'source.png')as image:pixels=np.asarray(image.convert('L'))
    original=load(native/'layout.json');source_reading=load(native/'source.reading.json')
    layout,tokens,audit=fuse(original,source_reading['tokens'],views,load(geometry/'segmentation.json')['heads'],pixels)
    sys.path.insert(0,str(ROOT/'round73'));from copisteria_replay import reading
    from copisteria import write
    if E.tostring(E.fromstring(write.write(reading(native))))!=E.tostring(E.parse(native/'source.musicxml').getroot()):
        raise ValueError('Native reading does not replay its owning XML')
    out.mkdir(parents=True)
    for name in ['source.png','layout.json','source.reading.json','source.musicxml']:
        shutil.copy2(native/name,out/name)
    shutil.copy2(native/'source.png',out/'original.png')
    if audit['added']:
        (out/'layout.json').write_text(json.dumps(layout),encoding='utf8')
        (out/'source.reading.json').write_text(json.dumps({**source_reading,'tokens':tokens}),encoding='utf8')
        (out/'source.musicxml').write_text(write.write(reading(out)),encoding='utf8')
    assert layout['syms'][:len(original['syms'])]==original['syms']
    assert all(tokens[k]==v for k,v in source_reading['tokens'].items())
    audit.update(native_case=str(native),view_manifest=str(view_manifest),geometry=str(geometry),
        source_sha256=digest,case=str(out),candidate=str(out/'source.musicxml'),
        inputs=[dict(path=str(p),sha256=sha(p))for p in inputs],experimental=True)
    (out/'fusion-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
    return audit


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native-case',type=Path,required=True)
    p.add_argument('--views',type=Path,required=True);p.add_argument('--geometry-dir',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=build(a.native_case,a.views,a.geometry_dir,a.out)
    print(json.dumps(dict(candidate=r['candidate'],added=len(r['added']),conflicts=len(r['conflicts']))))
