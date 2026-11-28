import argparse,ast,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'experimental')]
from evaluation_helpers import compare
from source_document_ties import sha
ap=argparse.ArgumentParser();ap.add_argument('--work',choices=['schumann','mendelssohn'],required=True);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
m=json.loads((a.run/'manifest.json').read_text());frozen=json.loads((a.run/'frozen-inputs.json').read_text());assert len(frozen)==217 and all(sha(r['path'])==r['sha256']for r in frozen)
candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256']and len(m['pages'])==m['complete_pdf_pages']==(2 if a.work=='schumann'else 4)
reference=ROOT/('round47/evaluation-only-publisher.musicxml'if a.work=='schumann'else'round34/unseen-new-work/evaluation-only-publisher.musicxml')
result=compare(reference,candidate);tree=ast.parse((ROOT/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-actual-midi','exec'),scope)
aa,_,_=scope['native'](reference.read_text());bb,raw,_=scope['native'](candidate.read_text());(a.run/'candidate.mid').write_bytes(raw)
dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in sorted(cc.items())]
expected=ROOT/('round56/assembled-development-v2.musicxml'if a.work=='schumann'else'round55/cached-complete-mendelssohn-v2/candidate.musicxml')
equal=ET.tostring(ET.parse(candidate).getroot())==ET.tostring(ET.parse(expected).getroot())
result.update(actual_midi={'expected':sum(aa.values()),'observed':sum(bb.values()),'matches':sum((aa&bb).values()),'full_equal':aa==bb,'missing':dump(aa-bb),'extra':dump(bb-aa)},candidate=str(candidate),candidate_sha256=sha(candidate),complete_pdf_pages=m['complete_pdf_pages'],cached_baseline=m['cached_baseline'],prefix_reinferred=m['prefix_reinferred'],upstream_reused_pages=[r['page']for r in m['pages']if r['upstream_stage_reused_with_hash_checks']],source_body_clock_changes=[{'page':r['page'],'changes':r['source_body_clock_changes']}for r in m['pages']],source_supported_document_tie_changes=m['source_supported_document_tie_changes'],all_frozen_entries_unchanged=len(frozen),matches_independent_development_or_previous_checkpoint_xml=equal,post_reference_development_not_new_blind_success=True,general_goal_complete=False)
assert not a.out.exists();a.out.write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','cached_baseline','prefix_reinferred','matches_independent_development_or_previous_checkpoint_xml']},indent=2));print('actual MIDI',{k:v for k,v in result['actual_midi'].items()if k not in ['missing','extra']})
