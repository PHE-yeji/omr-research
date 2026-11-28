import argparse,ast,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round66';sys.path[:0]=[str(R/'round34'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_meter_context import run as meter
from homr_xml_boundaries import apply as boundary
from source_volta_close import detect as close,apply as close_apply
from source_document_volta_export import run as document_volta
from source_document_ties import plan as ties,sha
from source_document_ties_export import apply as tie_apply
from evaluation_helpers import compare
ap=argparse.ArgumentParser();ap.add_argument('--version',type=int,required=True);a=ap.parse_args();V=f'v{a.version}';out=O/f'assembled-development-{V}';out.mkdir(exist_ok=False);manifest=json.loads((R/'round65/actual-complete-satie/manifest.json').read_text());rows=[{'page':q['page'],'case':q['case'],'candidate':str(O/f'page{q["page"]}-development-{V}.musicxml')}for q in manifest['pages']];mt=meter(rows,out/'meter');pp=[]
for row,mr in zip(rows,mt['pages']):
 page=row['page'];case=Path(row['case']);b=out/f'page{page}-boundaries.musicxml';audit=boundary(mr['candidate'],b,homr_forward_repeat_convention=True);p=close(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',b,audit['measure_maps'][1]);target=out/f'page{page}.musicxml'
 if p['proposals']:close_apply(p,b,case/'source.png',target)
 else:target.write_bytes(b.read_bytes())
 pp.append({**row,'candidate':str(target),'xml_boundary_measure_map':audit['measure_maps'][1]})
v=document_volta(pp,out/'volta');pp=v['pages'];root=ET.parse(pp[0]['candidate']).getroot();root.find('part')[:]=[];mi=0
for row in pp:
 for m in ET.parse(row['candidate']).findall('part/measure'):
  mi+=1;n=copy.deepcopy(m);n.set('number',str(mi));root.find('part').append(n)
assembled=out/'before-ties.musicxml';ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);p=ties(pp,assembled);candidate=out/'candidate.musicxml';tie_apply(p,assembled,candidate);reference=R/'round61/new-work-satie/evaluation-only-publisher.musicxml';result=compare(reference,candidate)
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);aa,_,_=scope['native'](reference.read_text());bb,raw,_=scope['native'](candidate.read_text());old,_,_=scope['native']((R/'round65/actual-complete-satie/candidate.musicxml').read_text());(out/'candidate.mid').write_bytes(raw)
result.update(actual_midi={'expected':sum(aa.values()),'observed':sum(bb.values()),'matches':sum((aa&bb).values()),'full_equal':aa==bb,'old_matches':sum((aa&old).values()),'old_matching_events_lost':sum(((aa&old)-(aa&bb)).values()),'new_matching_events_gained':sum(((aa&bb)-(aa&old)).values())},candidate=str(candidate),candidate_sha256=sha(candidate),reference_consumed_development_not_new_blind_success=True,general_goal_complete=False);(O/f'development-evaluation-{V}.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi']},indent=2))


