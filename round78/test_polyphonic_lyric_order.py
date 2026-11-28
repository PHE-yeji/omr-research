"""XML voice serialization must not reject real source reading order."""
import argparse
import importlib
import json
import sys
from pathlib import Path
from fractions import Fraction as F

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round72'))
from source_lyric_export import assign_characters as old

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    chars=[{'text':'啊','x':100.},{'text':'啊','x':180.}]
    anchors=[{'ordinal':64,'x':100.,'part':3,'measure':1,'voice':'3'},
             {'ordinal':63,'x':180.,'part':3,'measure':1,'voice':'2'}]
    events={64:{'part':3,'measure_index':1,'onset':'2','voice':'3','staff':'1'},
            63:{'part':3,'measure_index':1,'onset':'3','voice':'2','staff':'1'}}
    if a.module:
        m=importlib.import_module(a.module);accepted,rejected=m.assign(chars,anchors,14.,events)
    else:accepted,rejected=old(chars,anchors,14.)
    checks=[{'name':'time2-then-time3-keeps-both-syllables-despite-reversed-xml-ordinals','passed':len(accepted)==2}]
    if a.module:
        wrong={k:dict(v)for k,v in events.items()};wrong[64]['onset']='3';wrong[63]['onset']='2'
        accepted,_=m.assign(chars,anchors,14.,wrong)
        checks.append({'name':'positive-clock-contradiction-still-rejects-source-order','passed':not accepted})
        ambiguous={k:dict(v)for k,v in events.items()};ambiguous[63]['onset']='2'
        accepted,_=m.assign(chars,anchors,14.,ambiguous)
        checks.append({'name':'simultaneous-attacks-cannot-pretend-to-be-successive-syllables','passed':not accepted})
    r={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['all_passed']
