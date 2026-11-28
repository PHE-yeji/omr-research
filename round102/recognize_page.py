"""Experimental alternate-resolution page chain, preserving native predictions."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from scale_workflow import stage_commands

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',required=True,type=Path)
    parser.add_argument('--factor',required=True,type=float,
        help='Explicit experiment factor; higher resolution can introduce errors.')
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();out=args.out.resolve()
    steps=stage_commands(args.image.resolve(),out,args.factor)
    out.mkdir(parents=True,exist_ok=False);records=[]
    for name,arguments in steps:
        script={'native':'round86/read_image.py','alternate':'round102/read_scale.py',
                'geometry':'round89/extract_geometry.py'}.get(name,f'round{name}/recognize_page.py')
        command=[sys.executable,'-X','utf8',str(ROOT/script),*arguments]
        print(f'START {name}',flush=True);subprocess.run(command,cwd=ROOT,check=True)
        records.append(dict(stage=name,command=command,exit_code=0))
        (out/'completed-stages.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(candidate=str(out/'stage101/export/candidate.musicxml'),experimental=True,
        default_changed=False,automatic_winner_selection=False,whole_score_accuracy_verified=False),ensure_ascii=False))

if __name__=='__main__':main()
