"""Run each prior owning source stage in a completed, separate process."""
import json
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def stage_commands(image, out):
    out = Path(out)
    steps = []
    previous = None
    for version in [89,90,93,94,95,96,97]:
        inputs = ['--image',str(image)] if previous is None else ['--from-page-export',str(out/f'stage{previous}'/'export')]
        steps.append((version,[*inputs,'--out',str(out/f'stage{version}')]))
        previous = version
    return steps

def run(image,out):
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    records = []
    for version,arguments in stage_commands(image,out):
        command = [sys.executable,'-X','utf8',str(ROOT/f'round{version}'/'recognize_page.py'),*arguments]
        subprocess.run(command,check=True)
        records.append(dict(stage=version,command=command,exit_code=0))
        (out/'completed-stages.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    return out/'stage97/export'
