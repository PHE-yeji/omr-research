"""The source crop has a real 一 that the old reader discards as a dash."""
import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round72'))
from source_lyric_export import characters

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(exist_ok=False)
    old=json.loads((ROOT/'round72/lyric-rows-v4/jiewo/page-10/rows.json').read_text(encoding='utf-8'))['rows'][0]
    if a.module:
        module=importlib.import_module(a.module)
        row=module.recognize_row(ROOT/'round72/pages/jiewo/page-10/source.png',old,a.out/'probe')
    else:
        row=old
    text=''.join(c['text']for c in characters(row))
    checks=[{'name':'wide-spaced-source-has-an-explicit-sung-one','passed':'借我一场秋' in text}]
    result={'observed':text,'checks':checks,'all_passed':all(c['passed']for c in checks),
            'not_a_full_score_accuracy_test':True}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
