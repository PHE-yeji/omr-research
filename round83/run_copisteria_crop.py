"""All 28 supplied pages through current upstream; geometry captured unchanged."""
import dataclasses
import hashlib
import json
import shutil
import sys
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'round73/copisteria-source'
sys.path[:0]=[str(SOURCE/'src'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    out=ROOT/'round83/copisteria-right-crop-v1'
    out.mkdir(exist_ok=False)
    files=sorted(SOURCE.glob('src/**/*.py'))+sorted(SOURCE.glob('src/**/*.json'))+sorted(SOURCE.glob('models/**/*.pt'))+[Path(__file__).resolve()]
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    frozen+=load(ROOT/'round71/stack-final-frozen-v1.json')
    assert all(sha(p['path'])==p['sha256']for p in frozen)
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    import torch
    torch.set_num_threads(4)
    torch.manual_seed(20261111)
    from copisteria import pipeline,read
    from copisteria.paths import EVIDENCE
    model=read.load_model(EVIDENCE,'cuda')
    capture={}
    owning=pipeline.read_revised
    def captured(*args,**kwargs):
        rd=owning(*args,**kwargs)
        capture['layout']=dataclasses.asdict(rd.layout)
        return rd
    pipeline.read_revised=captured
    results=[]
    for source in load(ROOT/'round83/crop-inputs.json'):
        folder=out/source['work']/f'page-{source["page"]:02}'
        folder.mkdir(parents=True)
        image=folder/'source.png'
        assert sha(source['image'])==source['sha256']
        shutil.copyfile(source['image'],image)
        capture.clear()
        start=time.perf_counter()
        row={'work':source['work'],'page':source['page'],'completed':False,
             'source_image':str(image),'source_sha256':sha(image),
             'source_score_accuracy_verified':False,'whole_score_perfect_support_verified':False}
        try:
            details=pipeline.run_page(image,model,folder,device='cuda')
            torch.cuda.synchronize()
            candidate=folder/'source.musicxml'
            root=ET.parse(candidate).getroot()
            validator=schema()
            tree=etree.parse(str(candidate))
            row.update(completed=True,details=details,candidate=str(candidate),candidate_sha256=sha(candidate),
                       structure=analyze(candidate)[0],lyrics=len(root.findall('.//lyric')),
                       xsd_valid=validator.validate(tree),xsd_errors=[str(e)for e in validator.error_log])
        except Exception:
            row['failure']=traceback.format_exc()
            (folder/'failure.txt').write_text(row['failure'],encoding='utf-8')
        if capture:
            (folder/'layout.json').write_text(json.dumps(capture['layout'],default=str,indent=2))
        row['seconds']=round(time.perf_counter()-start,3)
        assert sha(image)==source['sha256']
        results.append(row)
        (out/'progress.json').write_text(json.dumps({'attempted':len(results),'expected':1,'pages':results},indent=2))
        print(json.dumps({k:v for k,v in row.items()if k not in ['failure','xsd_errors','source_image','source_sha256','candidate','candidate_sha256','structure']},ensure_ascii=False),flush=True)
    assert all(sha(p['path'])==p['sha256']for p in frozen)
    (out/'results.json').write_text(json.dumps({'pages':results,'expected':1,'attempted':len(results),
              'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))

if __name__=='__main__':main()
