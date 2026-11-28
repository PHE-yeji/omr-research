"""Apply the same source chord-triplet rule to every retained complete page export."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exports',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    records=[]
    for row in json.loads((a.exports/'results.json').read_text(encoding='utf8')):
        target=out/row['work']/f'page-{row["page"]:02}';target.mkdir(parents=True)
        print('START',row['work'],row['page'],flush=True)
        command=[sys.executable,'-X','utf8',str(ROOT/'round107/revise_export.py'),
                 '--from-page-export',str(Path(row['candidate']).parent),'--out',str(target/'export')]
        with(target/'run.log').open('w',encoding='utf8')as log:r=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        result=dict(work=row['work'],page=row['page'],candidate=str(target/'export/candidate.musicxml'),exit_code=r.returncode)
        if r.returncode==0:
            audit=json.loads((target/'export/audit.json').read_text(encoding='utf8'))
            result.update(groups=len(audit['source_timing_plan']['proposals']),changed_notes=len(audit['source_timing_transaction']['changed_notes']))
        records.append(result);(out/'progress.json').write_text(json.dumps(records,indent=2),encoding='utf8')
        print('DONE',result,flush=True)
        if r.returncode:raise SystemExit(r.returncode)
    (out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf8')


if __name__=='__main__':main()
