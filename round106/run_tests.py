"""Run local data regressions in separate interpreters; retain every failure."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);records=[]
    for number in [98,99,101,102,103,104,105,106]:
        suite=f'round{number}';start=time.monotonic()
        result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s',suite,'-p','test_*.py','-v'],
            cwd=ROOT,capture_output=True,encoding='utf8',errors='replace')
        output=result.stdout+result.stderr;(a.out/f'{suite}.log').write_text(output,encoding='utf8')
        count=re.search(r'Ran (\d+) tests?',output)
        record=dict(suite=suite,tests=int(count[1])if count else None,exit_code=result.returncode,
                    seconds=round(time.monotonic()-start,2))
        records.append(record);print(record,flush=True)
        (a.out/'progress.json').write_text(json.dumps(records,indent=2),encoding='utf8')
    (a.out/'results.json').write_text(json.dumps(records,indent=2),encoding='utf8')
    if any(r['exit_code']for r in records):raise SystemExit(1)


if __name__=='__main__':main()
