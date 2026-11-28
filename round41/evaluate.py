import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';sys.path[:0]=[str(OUT),str(ROOT/'round34'),str(ROOT/'round9')]
from source_quantized_export import apply
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());old=load(ROOT/'round40/entrypoint-final/manifest.json');p=load(OUT/'plan.json');target=OUT/'page3-development.musicxml';r=apply(p,old['pages'][2]['candidate'],target);schema().assertValid(etree.parse(str(target)));(OUT/'export-audit.json').write_text(json.dumps(r,indent=2));root=ET.parse(old['pages'][0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0
for page,row in enumerate(old['pages'],1):
    path=target if page==3 else Path(row['candidate']);mm=ET.parse(path).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    offset+=len(mm)
candidate=OUT/'assembled-development.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',candidate);(OUT/'evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'export':r,'strict':result['strict'],'perbar':result['native_per_bar'],'whole':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'source43':next(r for r in result['rows']if r['source_label']=='43')},indent=2))
