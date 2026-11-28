"""Create fused and primary-only source cases, then existing tie/clef revisions."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from build_case import build,ROOT

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--predictions',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    records=[]
    for row in load(a.predictions/'results.json'):
        destination=out/row['work']/f'page-{row["page"]:02}';destination.mkdir(parents=True)
        manifest=a.predictions/row['work']/f'page-{row["page"]:02}/views.json'
        # Explicit primary-only control uses the exact same new prediction.
        primary_manifest=destination/'primary-only-view.json';primary_manifest.write_text(json.dumps(row['views'][:1],indent=2),encoding='utf8')
        primary=build(row['native_case'],primary_manifest,row['geometry'],destination/'primary-only-case')
        fused=build(row['native_case'],manifest,row['geometry'],destination/'fused-case')
        scripts=[('round104/revise_case.py',destination/'fused-case',destination/'tie-revised-case'),
                 ('round105/revise_case.py',destination/'tie-revised-case',destination/'clef-revised-case')]
        with(destination/'revisions.log').open('w',encoding='utf8')as log:
            for script,case,target in scripts:
                subprocess.run([sys.executable,'-X','utf8',str(ROOT/script),'--case',str(case),
                                '--geometry-dir',row['geometry'],'--out',str(target)],cwd=ROOT,
                               stdout=log,stderr=subprocess.STDOUT,check=True)
        record=dict(work=row['work'],page=row['page'],native_case=row['native_case'],geometry=row['geometry'],
                    views=row['views'],primary_added=primary['added'],fused_added=fused['added'],conflicts=fused['conflicts'],
                    primary_case=str(destination/'primary-only-case'),fused_case=str(destination/'fused-case'),
                    case=str(destination/'clef-revised-case'))
        records.append(record);(out/'progress.json').write_text(json.dumps(records,indent=2),encoding='utf8')
        print(row['work'],row['page'],'primary',len(primary['added']),'fused',len(fused['added']),'conflicts',len(fused['conflicts']),flush=True)
    (out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf8')


if __name__=='__main__':main()
