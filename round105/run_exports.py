"""Same-source evidence replay for six PDF pages and changed older cases."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);records=[]
    old=load(ROOT/'round99/current-exports32-v1/results.json')['pages']
    for row in load(ROOT/'round105/cases38-v1/results.json'):
        if row['work']!='manjianghong-c'and not row['changes']:continue
        if row['work']=='manjianghong-c':previous=ROOT/f'round104/full-exports-v1/page-{row["page"]:02}/stage101/export/candidate.musicxml'
        else:previous=Path(next(p['candidate']for p in old if p['work']==row['work']and p['page']==row['page']))
        audit=load(previous.with_name('audit.json'));rows=load(audit['rows'])['source_interval_binding']['source_rows']
        target=out/row['work']/f'page-{row["page"]:02}';target.mkdir(parents=True)
        command=[sys.executable,'-X','utf8',str(ROOT/'round103/export_cached.py'),'--case',row['case'],
                 '--geometry-dir',row['geometry'],'--rows',rows,'--out',str(target)]
        print('START',row['work'],row['page'],flush=True)
        with(target/'stages.log').open('w',encoding='utf8')as log:process=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        record=dict(work=row['work'],page=row['page'],exit_code=process.returncode,
                    candidate=str(target/'stage101/export/candidate.musicxml'),source_case=row['case'],same_source_ocr_geometry_reused=True)
        records.append(record);(out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf8')
        print('DONE',row['work'],row['page'],process.returncode,flush=True)
        if process.returncode:raise SystemExit(process.returncode)


if __name__=='__main__':main()
