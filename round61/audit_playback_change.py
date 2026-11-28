import ast,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round61';tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
f=scope['native'];a,_,_=f((R/'round47/evaluation-only-publisher.musicxml').read_text());b,_,_=f((R/'round60/actual-complete-schumann/candidate.musicxml').read_text());c,_,_=f((O/'assembled-development-v1.musicxml').read_text())
dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in sorted(cc.items())]
lost,gained=(a&b)-(a&c),(a&c)-(a&b)
q={'old_matches':sum((a&b).values()),'new_matches':sum((a&c).values()),'lost_count':sum(lost.values()),'gained_count':sum(gained.values()),'old_matching_events_lost':dump(lost),'new_matching_events_gained':dump(gained),'reference_evaluation_only':True,'no_reference_or_candidate_modified':True,'matches_not_assumed_to_certify_source_correctness':True,'general_goal_complete':False}
assert(q['old_matches'],q['new_matches'],q['lost_count'],q['gained_count'])==(110,125,8,23)
(O/'playback-change-audit.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
