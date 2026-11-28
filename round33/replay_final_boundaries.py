"""Replay final exporter on the actual completed four-page entrypoint."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33/final-export-replay';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'round9')]
from homr_xml_boundaries import apply
from run_checks import schema
from lxml import etree
manifest=json.loads((ROOT/'round33/entrypoint-joplin/manifest.json').read_text());rows=[];validator=schema()
for row in manifest['pages']:
    source=Path(row['candidate_before_xml_boundaries']);target=OUT/(Path(row['case']).name+'.musicxml');audit=apply(source,target,homr_forward_repeat_convention=True);validator.assertValid(etree.parse(str(target)));assert target.read_bytes()==Path(row['candidate']).read_bytes()
    (target.with_suffix('.audit.json')).write_text(json.dumps(audit,indent=2));rows.append({'case':row['case'],'candidate':str(target),'candidate_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'matches_complete_entrypoint_output_bytes':True,'changes':len(audit['changes']),'withheld':len(audit['withheld'])})
assert len(rows)==4
(OUT/'results.json').write_text(json.dumps({'completed':4,'all4_match_entrypoint_bytes':True,'rows':rows},indent=2));print(json.dumps(rows,indent=2))
