"""Replay saved source plans using final transfer guards and notation output."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round29'))
from closed_octave_transfer import apply
old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};OUT=ROOT/'round29/regression-final';OUT.mkdir(exist_ok=True);rows=[]
for shard in [0,1]:
    for row in json.loads((ROOT/f'round29/regression-{shard}/results.json').read_text())['rows']:
        assert not row.get('error');folder=OUT/row['case'];folder.mkdir(exist_ok=True);p=json.loads((ROOT/f'round29/regression-{shard}'/row['case']/'plan.json').read_text());a=apply(p,Path(old[row['case']]['candidate']),folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));rows.append({'case':row['case'],'source_transactions':len(p['transactions']),'applied':len(a['changes']),'notation_scopes':len(a['closed_source_octave_notation_scopes']),'candidate':str(folder/'candidate.musicxml'),'byte_identical':Path(old[row['case']]['candidate']).read_bytes()==(folder/'candidate.musicxml').read_bytes(),'changes':a['changes'],'not_applied':a['not_applied']})
assert len(rows)==33;result={'pages':33,'source_inference_from_saved_round29_actual_runs':True,'transfer_guard_and_notation_replayed_with_current_implementation':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps([r for r in rows if r['applied']or r['not_applied']],indent=2))
