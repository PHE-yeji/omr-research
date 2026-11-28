import argparse
import ast
import json
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path[:0]=[str(R/'round34'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--work',choices=['satie','schumann','mendelssohn'],required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();assert not a.out.exists()
reference={'satie':R/'round61/new-work-satie/evaluation-only-publisher.musicxml','schumann':R/'round47/evaluation-only-publisher.musicxml','mendelssohn':R/'round34/unseen-new-work/evaluation-only-publisher.musicxml'}[a.work];old={'satie':R/'round66/assembled-development-v3/candidate.musicxml','schumann':R/'round65/cached-complete-schumann/candidate.musicxml','mendelssohn':R/'round65/cached-complete-mendelssohn/candidate.musicxml'}[a.work]
schema().assertValid(etree.parse(str(a.candidate)));result=compare(reference,a.candidate);tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);native=scope['native'];aa,_,_=native(reference.read_text());bb,raw,_=native(a.candidate.read_text());before,_,_=native(old.read_text());a.candidate.with_suffix('.mid').write_bytes(raw)
dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in sorted(cc.items())]
result.update(actual_midi={'expected':sum(aa.values()),'observed':sum(bb.values()),'matches':sum((aa&bb).values()),'full_equal':aa==bb,'old_matches':sum((aa&before).values()),'new_matches_gained':sum(((aa&bb)-(aa&before)).values()),'old_matches_lost':sum(((aa&before)-(aa&bb)).values()),'missing':dump(aa-bb),'extra':dump(bb-aa)},candidate=str(a.candidate.resolve()),schema_valid=True,reference_for_evaluation_only=True,reference_consumed_development_not_blind_success=True,general_goal_complete=False)
a.out.write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi']},indent=2))
