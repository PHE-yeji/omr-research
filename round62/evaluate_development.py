import ast,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round62';sys.path[:0]=[str(R/'round34'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from evaluation_helpers import compare
from source_document_ties import sha
reference=R/'round61/new-work-satie/evaluation-only-publisher.musicxml';candidate=O/'satie-development-v1.musicxml';result=compare(reference,candidate)
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
a,_,_=scope['native'](reference.read_text());b,raw,_=scope['native'](candidate.read_text());old,_,_=scope['native']((R/'round61/new-work-satie/sealed-first-assembled.musicxml').read_text());(O/'satie-development-v1.mid').write_bytes(raw)
result.update(candidate=str(candidate),candidate_sha256=sha(candidate),actual_midi={'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b,'old_matches':sum((a&old).values()),'old_matching_events_lost':sum(((a&old)-(a&b)).values()),'new_matching_events_gained':sum(((a&b)-(a&old)).values())},reference_consumed_development_not_new_blind_success=True,first_candidate_and_scores_preserved=True,general_goal_complete=False)
(O/'satie-development-evaluation-v1.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi']},indent=2))
