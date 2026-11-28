import json,sys,copy,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
manifest=json.loads((ROOT/'round43/entrypoint-final/manifest.json').read_text());pages=[Path(r['candidate'])for r in manifest['pages']];pages[2]=OUT/'page03-development-initial.musicxml';root=ET.parse(pages[0]).getroot();part=root.find('part');part[:]=[];offset=0
for p in pages:
 schema().assertValid(etree.parse(str(p)))
 for m in ET.parse(p).findall('part/measure'):
  n=copy.deepcopy(m);offset+=1;n.set('number',str(offset));part.append(n)
target=OUT/'assembled-development-initial.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)));result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',target);result.update(candidate=str(target),post_reference_development_not_unseen=True,general_goal_complete=False);(OUT/'evaluation-development-initial.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','native_per_bar']}));print(json.dumps({k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']}))
