"""Compare round15 actual outputs to the last accepted round14 artifacts."""
import collections, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
out=ROOT/'round15'; rows=json.loads((out/'prior-regression/results.json').read_text())
assert len(rows)==33
results=[]
for row in rows:
    name=row['case']; before=ROOT/'round14/final-verified'/name/'candidate.musicxml'; after=out/'prior-regression'/name/'candidate.musicxml'
    count=lambda p:collections.Counter(json.dumps({k:v for k,v in e.items() if k!='accidental'},sort_keys=True) for e in analyze(p)[1])
    b,a=count(before),count(after)
    results.append({'case':name,'byte_identical':before.read_bytes()==after.read_bytes(),'musical_events_identical':a==b,'missing':list((b-a).elements()),'extra':list((a-b).elements()),'xsd_valid':row['xsd_valid']})
result={'pages':33,'all_musical_events_preserved':all(r['musical_events_identical'] for r in results),'all_xsd_valid':all(r['xsd_valid'] for r in results),'rows':results,'general_goal_complete':False}
(out/'prior-regression-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({'pages':33,'byte_identical':sum(r['byte_identical'] for r in results),'changed':[r for r in results if not r['musical_events_identical']]},indent=2))
pages=[{'page':p,'candidate':str(out/'prior-regression'/f'op53-page-{p:02}'/'candidate.musicxml')} for p in range(1,15)]
(out/'op53-final-pages.json').write_text(json.dumps(pages,indent=2))
