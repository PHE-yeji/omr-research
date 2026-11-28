"""Actual MIDI evaluation only; original reference/candidates unmodified."""
import ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round60';tree=ast.parse((ROOT/'round45/audit_midi.py').read_text());scope={}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
native=scope['native'];a,_,_=native((ROOT/'round47/evaluation-only-publisher.musicxml').read_text());b,_,_=native((ROOT/'round59/actual-complete-schumann-v2/candidate.musicxml').read_text());c,_,_=native((OUT/'assembled-development-v2.musicxml').read_text());dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in sorted(cc.items())]
lost,gained=(a&b)-(a&c),(a&c)-(a&b);result={'old_matches':sum((a&b).values()),'new_matches':sum((a&c).values()),'old_matching_events_lost':dump(lost),'new_matching_events_gained':dump(gained),'lost_count':sum(lost.values()),'gained_count':sum(gained.values()),'reference_evaluation_only':True,'candidate_not_modified':True,'matching_not_assumed_to_certify_source_correctness':True}
assert result['old_matches']==107 and result['new_matches']==110
(OUT/'playback-change-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
