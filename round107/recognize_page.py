"""Fresh source image -> Round106 complete chain -> source chord-triplet timing."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path,required=True)
    p.add_argument('--factor',type=float,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    previous=out/'stage106'
    subprocess.run([sys.executable,'-X','utf8',str(ROOT/'round106/recognize_page.py'),'--image',str(a.image.resolve()),
                    '--factor',str(a.factor),'--out',str(previous)],cwd=ROOT,check=True)
    subprocess.run([sys.executable,'-X','utf8',str(ROOT/'round107/revise_export.py'),
                    '--from-page-export',str(previous/'stage101/export'),'--out',str(out/'export')],cwd=ROOT,check=True)
    print(json.dumps(dict(candidate=str(out/'export/candidate.musicxml'),experimental=True,whole_score_accuracy_verified=False)))


if __name__=='__main__':main()
