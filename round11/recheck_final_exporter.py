"""Prove zero-backup fix preserves prior valid candidates byte for byte."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_cadenza import export_candidate
from source_accidentals import apply
out=ROOT/'round11/final-exporter-regression';out.mkdir(exist_ok=True);rows=[]
cases=[]
for p in (ROOT/'round11/regression').glob('*/candidate.musicxml'):
    cases.append((p.parent.name,ROOT/'round10/checks-final'/p.parent.name/'source-events.json',p.parent/'plan.json',p))
cases.append(('schubert',ROOT/'round11/runner-schubert/page-01/source-events.json',ROOT/'round11/runner-schubert/page-01/source-accidentals-plan.json',ROOT/'round11/runner-schubert/page-01/source.candidate.musicxml'))
cases.append(('moonlight-frozen',ROOT/'round11/moonlight-independent-test/page-01/source-events.json',ROOT/'round11/moonlight-independent-test/page-01/source-accidentals-plan.json',ROOT/'round11/moonlight-independent-test/page-01/source.candidate.musicxml'))
for page in range(1,7):
    p=ROOT/'round11/op53-full-entrypoint'/f'page-{page:02}'
    cases.append((f'op53-page-{page:02}',p/'source-events.json',p/'source-accidentals-plan.json',p/'source.candidate.musicxml'))
for name,gp,pp,old in cases:
    folder=out/name;folder.mkdir(exist_ok=True);raw=folder/'reconstruction.musicxml';final=folder/'candidate.musicxml'
    export_candidate(json.loads(gp.read_text()),raw);apply(json.loads(pp.read_text()),raw,final)
    equal=old.read_bytes()==final.read_bytes();row={'case':name,'byte_identical_to_original_valid_output':equal,'final_sha256':hashlib.sha256(final.read_bytes()).hexdigest()}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(r['byte_identical_to_original_valid_output']for r in rows)
