"""Read both predetermined alternate sizes for all38 inputs; no reference input."""
import argparse
import json
from pathlib import Path
import time

from read_pair import read_views,models,ROOT

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--factor',type=float,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    cases=[]
    for page in range(1,7):
        audit=load(ROOT/f'round100/first-pass-v1/page-{page:02}/export/audit.json')
        cases.append(dict(work='manjianghong-c',page=page,native_case=audit['case'],geometry=audit['geometry_dir']))
    cases.extend(dict(work=p['work'],page=p['page'],native_case=p['native_case'],geometry=p['geometry_dir'])
                 for p in load(ROOT/'round103/old-controls32-v1/results.json'))
    detector,model=models();records=[]
    for row in cases:
        start=time.monotonic();print('START',row['work'],row['page'],flush=True)
        views=read_views(row['native_case'],out/row['work']/f'page-{row["page"]:02}',a.factor,detector,model)
        records.append(dict(**row,views=views,factor=a.factor,seconds=round(time.monotonic()-start,2)))
        (out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf8')
        print('DONE',row['work'],row['page'],[p['size']for p in views],flush=True)


if __name__=='__main__':main()
