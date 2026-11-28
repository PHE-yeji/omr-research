"""Printed male/female role labels are not sung Chinese syllables."""
import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round72'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module',default='source_lyric_export');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);m=importlib.import_module(a.module)
    row={'segments':[{'characters':[{'text':c,'confidence':.99,'box':[[i*20,0],[i*20+18,0],[i*20+18,30],[i*20,30]]}for i,c in enumerate('(男)亲人(哪)送水')]}]}
    observed=''.join(c['text']for c in m.characters(row))
    checks=[{'name':'male-role-excluded-and-parenthesized-na-retained','passed':observed=='亲人哪送水'}]
    result={'observed':observed,'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
