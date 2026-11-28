import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/joplin-whole-document';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
rows=json.loads((ROOT/'round34/production-regression/results.json').read_text())['actual_rows'];paths=[Path(r['candidate'])for r in rows];root=ET.parse(paths[0]).getroot();part=root.find('part')
for m in list(part):part.remove(m)
offset=0;expected=[];page_map=[]
for page,p in enumerate(paths,1):
    mm=ET.parse(p).findall('part/measure');events=analyze(p)[1]
    for j,m in enumerate(mm,1):
        n=copy.deepcopy(m);n.set('number',str(offset+j-1));part.append(n)
    expected.extend({**n,'measure_index':offset+n['measure_index'],'measure_label':str(offset+n['measure_index']-1)}for n in events);page_map.append({'page':page,'source':str(p),'bars':len(mm),'global_indices':[offset+1,offset+len(mm)]});offset+=len(mm)
candidate=OUT/'assembled-candidate.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);assert analyze(candidate)[1]==expected;schema().assertValid(etree.parse(str(candidate)))
reference=ROOT/'round32/unseen-different-engraving/evaluation-only-publisher.musicxml';result=compare(reference,candidate);result.update(work='Joplin Maple Leaf Rag all four source pages',post_reference_development_not_unseen=True,assembly_preserves_all_page_note_rest_events=True,page_map=page_map,candidate=str(candidate),general_goal_complete=False);(OUT/'evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['rows','page_map','native_whole_document']},indent=2));print(json.dumps({k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},indent=2))
