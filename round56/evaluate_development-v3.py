import ast,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from homr_xml_boundaries import apply as boundaries
from source_volta_close import detect,apply
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
manifest=json.loads((ROOT/'round55/actual-complete-schumann-v2/manifest.json').read_text());finals=[]
for row in manifest['pages']:
    page=row['page'];case=Path(row['case']);stage=ROOT/f'round56/page{page}-body-clock-development-v3.musicxml';boundary=ROOT/f'round56/page{page}-boundaries-v3.musicxml';audit=boundaries(stage,boundary,homr_forward_repeat_convention=True);p=detect(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',boundary,audit['measure_maps'][1]);final=ROOT/f'round56/page{page}-final-v3.musicxml'
    if p['proposals']:apply(p,boundary,case/'source.png',final)
    else:final.write_bytes(boundary.read_bytes())
    schema().assertValid(etree.parse(str(final)));finals.append(final)
root=ET.parse(finals[0]).getroot();root.find('part')[:]=[];i=0
for path in finals:
    for m in ET.parse(path).findall('part/measure'):i+=1;n=copy.deepcopy(m);n.set('number',str(i));root.find('part').append(n)
candidate=ROOT/'round56/assembled-development-v3.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(candidate)));reference=ROOT/'round47/evaluation-only-publisher.musicxml';result=compare(reference,candidate);tree=ast.parse((ROOT/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);aa,_,_=scope['native'](reference.read_text());bb,raw,_=scope['native'](candidate.read_text());(ROOT/'round56/development-v3.mid').write_bytes(raw);result.update(actual_midi={'expected':sum(aa.values()),'observed':sum(bb.values()),'matches':sum((aa&bb).values()),'full_equal':aa==bb},post_reference_development_not_new_blind_success=True,general_goal_complete=False,candidate=str(candidate));out=ROOT/'round56/development-evaluation-v3.json';assert not out.exists();out.write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi']},indent=2))

