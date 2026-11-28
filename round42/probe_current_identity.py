import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(ROOT/'scripts')]
from score_mapping import read_notes
primary=ROOT/'round41/entrypoint-final/baseline/page-03/source.musicxml';candidate=ROOT/'round41/entrypoint-final/source-volta-close/page-03.musicxml';fields=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord','clef'];aa=[]
for p in [primary,candidate]:
    r=ET.parse(p).getroot();notes=[n for n in read_notes(r)if n['measure']==9];c=collections.Counter(tuple(n[k]for k in fields)+(n['node'].findtext('type'),len(n['node'].findall('dot')))for n in notes);mm=r.findall('part/measure')[8];positions=[{'index':i,'xml':ET.tostring(c,encoding='unicode')}for i,c in enumerate(mm)if c.tag=='attributes'];aa.append((c,positions));print(p.name,'attributes',json.dumps(positions))
for label,c in [('only_primary',aa[0][0]-aa[1][0]),('only_candidate',aa[1][0]-aa[0][0])]:print(label,json.dumps([dict(zip(fields+['type','dots'],k))for k in c.elements()],indent=2))
