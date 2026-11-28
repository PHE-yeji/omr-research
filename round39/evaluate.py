import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';sys.path[:0]=[str(OUT),str(ROOT/'round34'),str(ROOT/'round9')]
from source_contested_export import apply
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
p=json.loads((OUT/'plan.json').read_text());target=OUT/'assembled-development.musicxml'
r=apply(p,ROOT/'round38/full-entrypoint-assembled.musicxml',target);schema().assertValid(etree.parse(str(target)))
(OUT/'export-audit.json').write_text(json.dumps(r,indent=2))
result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',target)
(OUT/'evaluation.json').write_text(json.dumps(result,indent=2))
print(json.dumps({'export':r,'strict':result['strict'],'native_per_bar':result['native_per_bar'],'whole_native':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'remaining':[r['source_label']for r in result['rows']if not r['strict_complete']]},indent=2))
