import ast,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round53';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from evaluation_helpers import compare
from homr_xml_boundaries import apply as boundaries
from source_volta_close import detect,apply
from run_checks import schema
from lxml import etree
stage=OUT/'page1-chord-development-stage.musicxml';boundary=OUT/'page1-chord-boundaries.musicxml';audit=boundaries(stage,boundary,homr_forward_repeat_convention=True);case=ROOT/'round48/actual-page1-development/baseline/page-01';closing=detect(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',boundary,audit['measure_maps'][1]);final=OUT/'page1-chord-development-final.musicxml'
if closing['proposals']:apply(closing,boundary,case/'source.png',final)
else:final.write_bytes(boundary.read_bytes())
schema().assertValid(etree.parse(str(final)));old=json.loads((ROOT/'round47/first-inference/manifest.json').read_text());paths=[final,Path(old['pages'][1]['candidate'])];root=ET.parse(final).getroot();part=root.find('part');part[:]=[];i=0
for path in paths:
    for m in ET.parse(path).findall('part/measure'):
        i+=1;n=copy.deepcopy(m);n.set('number',str(i));part.append(n)
target=OUT/'assembled-chord-development.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)));reference=ROOT/'round47/evaluation-only-publisher.musicxml';result=compare(reference,target);tree=ast.parse((ROOT/'round45/audit_midi.py').read_text());selected=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'];scope={};exec(compile(ast.Module(body=selected,type_ignores=[]),'independent-midi-evaluation','exec'),scope);a,_,_=scope['native'](reference.read_text());b,raw,_=scope['native'](target.read_text());(OUT/'development.mid').write_bytes(raw);result.update(actual_midi={'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b},post_reference_development_not_unseen_success=True,production_not_modified=True,no_pitched_notes_added_or_deleted=True,candidate=str(target),general_goal_complete=False);(OUT/'development-evaluation-v1.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','native_per_bar','actual_midi']},indent=2))

