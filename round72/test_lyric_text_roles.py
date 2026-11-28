"""Role labels before a lyric are not sung syllables."""
import argparse
import importlib
import json
from pathlib import Path

ap=argparse.ArgumentParser()
ap.add_argument('--module',default='source_lyric_export')
ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args();a.out.mkdir(exist_ok=False)
reader=importlib.import_module(a.module).characters
def row(text):
    return {'segments':[{'characters':[{'text':c,'confidence':1,'box':[[i,0],[i+1,0],[i+1,1],[i,1]]} for i,c in enumerate(text)]}]}
cases=[('(女独)横断山','横断山'),('（合）横断山，','横断山，'),('(第一遍女声、第二遍男声)亲人(哪)','亲人哪'),('啊（哪）','啊哪')]
tests=[]
for source,expected in cases:
    observed=''.join(x['syllable_text']for x in reader(row(source)))
    tests.append({'source':source,'expected':expected,'observed':observed,'passed':observed==expected})
(a.out/'results.json').write_text(json.dumps({'tests':tests,'all_passed':all(t['passed']for t in tests)},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(tests,ensure_ascii=False,indent=2))
assert all(t['passed']for t in tests)
