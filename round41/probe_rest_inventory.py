import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_clock import replay
from xml_events import analyze
load=lambda p:json.loads(Path(p).read_text());case=ROOT/'round40/entrypoint-final/baseline/page-03';tt=load(case/'tokens.json');tagged=replay(tt,[]);primary=ET.parse(case/'source.musicxml');rows=[]
for mi in [10]:
    a=[n for n in tagged.findall('part/measure')[mi-1].findall('note')if n.find('rest')is not None];events=[e for e in analyze(case/'source.musicxml')[1]if e['measure_index']==mi and e['rest']]
    for n,e in zip(a,events):
        key=n.get('omr-clock-token');pi,ti=map(int,key.split(':'));rows.append({'token':tt[pi-1][ti],'token_index':ti,'node':ET.tostring(n,encoding='unicode'),'event':e})
(OUT/'rest-inventory.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
