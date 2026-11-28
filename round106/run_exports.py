"""Replay all 38 cases with explicitly retained same-source OCR and geometry."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cases',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    old=load(ROOT/'round99/current-exports32-v1/results.json')['pages'];records=[]
    for row in load(a.cases/'results.json'):
        if row['work']=='manjianghong-c':previous=ROOT/f'round105/full-exports-v1/manjianghong-c/page-{row["page"]:02}/stage101/export/candidate.musicxml'
        else:previous=Path(next(p['candidate']for p in old if p['work']==row['work']and p['page']==row['page']))
        audit=load(previous.with_name('audit.json'));rows=load(audit['rows'])['source_interval_binding']['source_rows']
        target=out/row['work']/f'page-{row["page"]:02}';target.mkdir(parents=True)
        command=[sys.executable,'-X','utf8',str(ROOT/'round103/export_cached.py'),'--case',row['case'],
                 '--geometry-dir',row['geometry'],'--rows',rows,'--out',str(target)]
        print('START',row['work'],row['page'],flush=True)
        with(target/'stages.log').open('w',encoding='utf8')as log:process=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        records.append(dict(work=row['work'],page=row['page'],candidate=str(target/'stage101/export/candidate.musicxml'),
                            case=row['case'],exit_code=process.returncode,cached_same_original_geometry_ocr=True))
        (out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf8');print('DONE',row['work'],row['page'],process.returncode,flush=True)
        if process.returncode:raise SystemExit(process.returncode)


if __name__=='__main__':main()
