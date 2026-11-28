"""Fresh original -> native + bounded alternate pair -> source head/tie/clef pipeline."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from scale_fusion import scale_sizes

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round103'))
from recognize_page import export_stages


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path,required=True)
    p.add_argument('--factor',type=float,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();scale_sizes(2080,a.factor);out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    native=out/'native-first-prediction';views=out/'paired-predictions';geometry=out/'independent-geometry'
    fused=out/'fused-case';ties=out/'tie-revised-case';clefs=out/'clef-revised-case'
    steps=[('round86/read_image.py',['--image',str(a.image.resolve()),'--out',str(native)]),
           ('round106/read_pair.py',['--native-case',str(native),'--factor',str(a.factor),'--out',str(views)]),
           ('round89/extract_geometry.py',['--image',str(native/'source.png'),'--out',str(geometry)]),
           ('round106/build_case.py',['--native-case',str(native),'--views',str(views/'views.json'),
                                     '--geometry-dir',str(geometry),'--out',str(fused)]),
           ('round104/revise_case.py',['--case',str(fused),'--geometry-dir',str(geometry),'--out',str(ties)]),
           ('round105/revise_case.py',['--case',str(ties),'--geometry-dir',str(geometry),'--out',str(clefs)])]
    for script,args in steps:
        print('START '+script,flush=True)
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/script),*args],cwd=ROOT,check=True)
    candidate=export_stages(clefs,geometry,out)
    print(json.dumps(dict(candidate=str(candidate),experimental=True,default_changed=False,
                          whole_page_winner_selection=False,whole_score_accuracy_verified=False)))


if __name__=='__main__':main()
