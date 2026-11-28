"""Run all current source-gated exports on alternate-scale readings.

Same-image geometry and OCR are reused with their original hashes. They are
not manual reference data. This diagnostic cohort does not change defaults.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))

def main():
    out=ROOT/'round102/exports3072-v1';out.mkdir(exist_ok=False);records=[]
    for page in range(1,7):
        dest=out/f'page-{page:02}';dest.mkdir()
        current=load(ROOT/f'round100/first-pass-v1/page-{page:02}/export/audit.json')
        trial=ROOT/f'round102/scale-trials-v1/scale-3072/page-{page:02}'
        case=dest/'first-prediction';case.mkdir()
        for name in ['source.png','original.png']:
            shutil.copy2(Path(current['case'])/'source.png',case/name)
        for before,after in [('layout.json','layout.json'),('reading.json','source.reading.json'),
                             ('source.musicxml','source.musicxml'),('detections.json','source.dets_v7_3072.json')]:
            shutil.copy2(trial/before,case/after)
        rows=load(current['rows'])['source_interval_binding']['source_rows']
        commands=[];previous=None
        for version in [89,90,93,94,95,96,97,98,99,101]:
            arguments=['--case',str(case),'--rows',rows,'--geometry-dir',current['geometry_dir']] if version==89 else ['--from-page-export',str(previous)]
            target=dest/f'stage{version}'
            commands.append([sys.executable,'-X','utf8',str(ROOT/f'round{version}/recognize_page.py'),*arguments,'--out',str(target)])
            previous=target/('export/score' if version==98 else 'export')
        print(f'PAGE {page} START',flush=True);start=time.time();record=dict(page=page,size=3072,
            independent_geometry_and_ocr_reused_from_same_original_source=True,
            candidate=str(previous/'candidate.musicxml'),manual_reference_used=False,commands=commands)
        with (dest/'stages.log').open('w',encoding='utf8') as log:
            for command in commands:
                result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                if result.returncode:
                    record.update(success=False,failed_command=command,exit_code=result.returncode);break
            else:record['success']=True
        record['seconds']=round(time.time()-start,2);records.append(record)
        (out/'progress.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps({k:v for k,v in record.items() if k!='commands'},ensure_ascii=False),flush=True)
    (out/'results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
