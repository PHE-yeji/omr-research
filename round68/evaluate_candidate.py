"""Evaluation-only; never imported by any recognition runner."""
import argparse,ast,hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round34'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();assert not a.out.exists();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();before={str(p):sha(p)for p in [a.reference,a.candidate]};schema().assertValid(etree.parse(str(a.candidate)));result=compare(a.reference,a.candidate)
t=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope);aa,_,_=scope['native'](a.reference.read_text());bb,raw,_=scope['native'](a.candidate.read_text());midi=a.out.with_suffix('.candidate.mid');midi.write_bytes(raw);result.update(actual_midi={'expected':sum(aa.values()),'observed':sum(bb.values()),'matches':sum((aa&bb).values()),'full_equal':aa==bb},candidate=str(a.candidate.resolve()),candidate_sha256=sha(a.candidate),reference=str(a.reference.resolve()),reference_sha256=sha(a.reference),all_input_score_bytes_unchanged=before=={str(p):sha(p)for p in [a.reference,a.candidate]},general_goal_complete=False);assert result['all_input_score_bytes_unchanged'];a.out.write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','actual_midi']},indent=2))
