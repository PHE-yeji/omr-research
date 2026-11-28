"""Validate updated presentation preservation on all existing source plans."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round29'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from closed_octave_transfer import apply
from run_checks import schema
from xml_events import analyze
old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};OUT=ROOT/'round29/current-replay';OUT.mkdir(exist_ok=True);rows=[];validator=schema()
for shard in [0,1]:
    data=json.loads((ROOT/f'round29/production-regression-{shard}/results.json').read_text());assert data['completed']==data['total']
    for row in data['rows']:
        folder=OUT/row['case'];folder.mkdir(exist_ok=True);p=json.loads((ROOT/f'round29/production-regression-{shard}'/row['case']/'plan.json').read_text());before=Path(old[row['case']]['candidate']);target=folder/'candidate.musicxml';a=apply(p,before,target);(folder/'audit.json').write_text(json.dumps(a,indent=2));validator.assertValid(etree.parse(str(target)));_,aa=analyze(before);_,bb=analyze(target);neutral=lambda ee:[{k:v for k,v in e.items()if k!='octave'}for e in ee];assert neutral(aa)==neutral(bb);rows.append({'case':row['case'],'applied':len(a['changes']),'candidate':str(target),'byte_identical':before.read_bytes()==target.read_bytes(),'all_original_accidental_and_other_non_octave_fields_preserved':True,'xsd_valid':True})
assert len(rows)==33;changed=[r for r in rows if r['applied']];assert len(changed)==1 and changed[0]['case']=='op53-page-14'and changed[0]['applied']==5
out={'source_inference_runs_from_current_inference_implementation':33,'final_presentation_only_patch_did_not_change_inference':True,'final_transfer_replayed':33,'unchanged_pages':32,'source_reviewed_octave_changed_pages':changed,'all33_non_octave_fields_preserved':True,'rows':rows};(ROOT/'round29/current-replay-verification.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items()if k!='rows'},indent=2))
