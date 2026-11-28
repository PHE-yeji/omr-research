"""Record source neighbors, original XML events and forwards for detector hits."""
import json
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
rows=load(ROOT/'round79/crop-detector-v1/results.json')
traces=[]
for r in rows:
    if not any(v['hits']for v in r['views']):continue
    x,y=r['source_head']['center'];u=r['source_unit']
    folder=f"{r['work']}/page-{r['page']:02}"
    case=ROOT/'round73/copisteria-first-v1'/folder
    layout=load(case/'layout.json')
    staff=min(range(len(layout['staves'])),key=lambda i:abs((layout['staves'][i]['y0']+layout['staves'][i]['y1'])/2-y))
    own=[n for n in load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json')['notes']if n.get('proof')and n['proof'].get('source_box')and n['proof']['source_staff_index']==staff]
    own.sort(key=lambda n:abs((n['proof']['source_box'][0]+n['proof']['source_box'][2])/2-x))
    nearest=own[:4]
    rawxml=case/'source.musicxml';events=analyze(rawxml)[1]
    root=ET.parse(rawxml).getroot()
    measures=set((n['part'],n['measure'])for n in nearest[:2])
    contexts=[]
    for pi,mi in sorted(measures):
        m=root.findall('part')[pi-1].findall('measure')[mi-1]
        contexts.append({'part':pi,'measure':mi,'xml':ET.tostring(m,encoding='unicode'),
            'events':[e for e in events if e['part']==pi and e['measure_index']==mi]})
    item={'index':r['review_index'],'work':r['work'],'page':r['page'],'native_staff':staff,'nearest':nearest,'contexts':contexts}
    traces.append(item)
    print(item['index'],r['work'],r['page'],'staff',staff,'nearest',[(n['note_ordinal_with_rests'],n['part'],n['measure'],round((n['proof']['source_box'][0]+n['proof']['source_box'][2])/2-x,1),n['proof']['written_event'])for n in nearest[:2]])
    for c in contexts:
        m=root.findall('part')[c['part']-1].findall('measure')[c['measure']-1]
        print('  m',c['part'],c['measure'],'forwards',[ET.tostring(f,encoding='unicode').strip()for f in m.findall('forward')])
(ROOT/'round79/source-gap-traces-v1.json').write_text(json.dumps(traces,indent=2))
