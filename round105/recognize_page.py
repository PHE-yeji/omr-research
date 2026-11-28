"""Fresh original page -> local head/tie repair -> source opening/carry clefs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round103'))
from recognize_page import export_stages
sys.path.insert(0,str(ROOT/'round102'))
from scale_workflow import trial_size


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path,required=True)
    p.add_argument('--factor',type=float,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();trial_size(2080,a.factor);out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    native=out/'native-first-prediction';alternate=out/'alternate-first-prediction';geometry=out/'independent-geometry'
    recovered=out/'recovered-case';ties=out/'tie-revised-case';clefs=out/'clef-revised-case'
    steps=[('round86/read_image.py',['--image',str(a.image.resolve()),'--out',str(native)]),
           ('round102/read_scale.py',['--native-case',str(native),'--factor',str(a.factor),'--out',str(alternate)]),
           ('round89/extract_geometry.py',['--image',str(native/'source.png'),'--out',str(geometry)]),
           ('round103/build_case.py',['--native-case',str(native),'--alternate-case',str(alternate),'--geometry-dir',str(geometry),'--out',str(recovered)]),
           ('round104/revise_case.py',['--case',str(recovered),'--geometry-dir',str(geometry),'--out',str(ties)]),
           ('round105/revise_case.py',['--case',str(ties),'--geometry-dir',str(geometry),'--out',str(clefs)])]
    for script,args in steps:
        print('START '+script,flush=True)
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/script),*args],cwd=ROOT,check=True)
    candidate=export_stages(clefs,geometry,out)
    print(json.dumps(dict(candidate=str(candidate),experimental=True,default_changed=False,whole_score_accuracy_verified=False)))


if __name__=='__main__':main()
