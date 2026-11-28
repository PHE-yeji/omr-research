"""Apply the new publication gate after the existing accepted Op.53 pipeline."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;R=ROOT.parent
sys.path[:0]=[str(R/'homr'),str(ROOT/'scripts')]
import torch
torch.set_num_threads(4)
import onnxruntime as ort
ort.preload_dlls()
import homr.main as main
from repair_octave import repair
from atomic_octave import publish
cfg=main.ProcessingConfig(False,False,False,False,-1,True,True,False,False)
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'regression-op53-round3');args=ap.parse_args()
out=args.out;out.mkdir(exist_ok=True,parents=True)
cache=out/'segmentation';cache.mkdir(exist_ok=True)
rows=[]
for page in range(1,15):
    stem=f'page-{page:02d}';base=R/'homr-cadenza/fresh-run'
    image=base/'base/primary'/(stem+'.png')
    sha=hashlib.sha256(image.read_bytes()).hexdigest()
    old=base/'segmentation'/(stem+'.json');target=cache/(stem+'.json')
    previous=ROOT/'regression-op53/segmentation'/(stem+'.json')
    if not old.exists() and previous.exists():old=previous
    if old.exists():geometry=json.loads(old.read_text());assert geometry['image_sha256']==sha
    elif target.exists():geometry=json.loads(target.read_text());assert geometry['image_sha256']==sha
    else:
        single=main.detect_single_staffs(str(image),cfg)
        symbols=main.predict_symbols(single.debug,single.predictions)
        geometry={'image_sha256':sha,'heads':[{'center':list(map(float,single.to_input_image(h.center))),
                                              'size':list(map(float,h.size))} for h in symbols.noteheads],
                  'staffs':[{'points':[{'source_lines':[list(map(float,single.to_input_image((p.x,y)))) for y in p.y]}
                                      for p in staff.grid]} for staff in single.staffs]}
        target.write_text(json.dumps(geometry,indent=2))
    primary=base/'final'/(stem+'.musicxml');candidate=out/(stem+'.candidate.musicxml')
    audit=repair(image,primary,base/'base/primary'/(stem+'.tokens.json'),geometry,candidate)
    pub=publish(primary,candidate,audit,out/(stem+'.musicxml'))
    row={'page':page,'candidate_changes':audit['modified_notes'],'published_changes':pub['published_modified_notes'],
         'status':pub['status'],'alignment_rejections':len(audit['alignment_rejections'])}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
