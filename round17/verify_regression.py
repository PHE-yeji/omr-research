"""Verify current cached reconstructions against exact previously accepted files."""
import collections,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
OUT=ROOT/'round17';rows=json.loads((OUT/'prior-regression-final/results.json').read_text());assert len(rows)==33
checks=[]
for row in rows:
    name=row['case'];before=ROOT/'round15/prior-regression'/name/'candidate.musicxml';after=OUT/'prior-regression-final'/name/'candidate.musicxml'
    count=lambda p:collections.Counter(json.dumps({k:v for k,v in e.items()if k!='accidental'},sort_keys=True)for e in analyze(p)[1])
    b,a=count(before),count(after)
    checks.append({'case':name,'byte_identical':before.read_bytes()==after.read_bytes(),'musical_events_identical':a==b,'missing':list((b-a).elements()),'extra':list((a-b).elements()),'xsd_valid':row['xsd_valid']})
op45=OUT/'op45-regression/page-04/source.candidate.musicxml';old=ROOT/'round15/runner-op45-final/page-04/source.candidate.musicxml'
result={'pages':33,'byte_identical_pages':sum(r['byte_identical']for r in checks),'all_musical_events_preserved':all(r['musical_events_identical']for r in checks),'all_xsd_valid':all(r['xsd_valid']for r in checks),'rows':checks,
 'op45_actual_entry_candidate_byte_identical':op45.read_bytes()==old.read_bytes(),'op45_sha256':hashlib.sha256(op45.read_bytes()).hexdigest(),'general_goal_complete':False}
(OUT/'prior-regression-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2));print(json.dumps([r for r in checks if not r['musical_events_identical']],indent=2))
(OUT/'op53-final-pages.json').write_text(json.dumps([{'page':p,'candidate':str(OUT/'prior-regression-final'/f'op53-page-{p:02}'/'candidate.musicxml')}for p in range(1,15)],indent=2))
