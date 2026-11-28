"""Create a reversible whole-PDF grace layer after source-ledger repair."""
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round70';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();old=json.loads((R/'round69/stack-frozen-v1.json').read_text());assert len(old)==282 and all(sha(q['path'])==q['sha256']for q in old);target=O/'run_source_supported.py';assert not target.exists();s=(R/'round69/run_source_supported.py').read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
replace("sys.path[:0]=[str(ROOT/'round69'),","sys.path[:0]=[str(ROOT/'round70'),str(ROOT/'round69'),")
replace('from source_ordinary_ledger_pitch import plan as ledger_plan,apply as ledger_apply','from source_ordinary_ledger_pitch import plan as ledger_plan,apply as ledger_apply\nfrom source_missing_grace import plan as grace_missing_plan,apply as grace_missing_apply')
replace("ap.add_argument('--no-ledger-pitch',action='store_true');a=ap.parse_args()","ap.add_argument('--no-ledger-pitch',action='store_true');ap.add_argument('--no-missing-grace',action='store_true');a=ap.parse_args()")
replace("load(ROOT/'round68/assembly-stack-frozen-v1.json')","load(ROOT/'round69/stack-frozen-v1.json')")
replace("    files={Path(r['path'])for r in load(ROOT/'round69/stack-frozen-v1.json')}","    files={ROOT/'round70'/name for name in ['source_small_beam_group.py','source_complete_header_key.py','source_grace_accidental_lane.py','source_missing_grace.py']}|{Path(r['path'])for r in load(ROOT/'round69/stack-frozen-v1.json')}")
replace("'source_ordinary_ledger_pitch_enabled':not a.no_ledger_pitch,","'source_missing_grace_enabled':not a.no_missing_grace,'source_ordinary_ledger_pitch_enabled':not a.no_ledger_pitch,")
replace("        row.update(page=page,candidate_sha256=sha(candidate));","        if not a.no_missing_grace:\n            gp=grace_missing_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'missing-grace-plan.json').write_text(json.dumps(gp,indent=2));target=folder/'missing-grace.musicxml';audit=grace_missing_apply(gp,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'missing-grace-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_missing_grace=str(candidate),candidate=str(target),source_missing_grace_changes=audit['changes']);candidate=target\n        row.update(page=page,candidate_sha256=sha(candidate));")
compile(s,str(target),'exec');target.write_text(s);freeze=old+[{'path':str(p),'sha256':sha(p)}for p in [O/'source_small_beam_group.py',O/'source_complete_header_key.py',O/'source_grace_accidental_lane.py',O/'source_missing_grace.py',target]];assert len(freeze)==287 and len({q['path']for q in freeze})==287;(O/'stack-frozen-v1.json').write_text(json.dumps(freeze,indent=2));print('287-input isolated whole-PDF grace recovery prepared')
