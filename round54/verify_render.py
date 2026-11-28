import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
out=ROOT/'round54';folder=out/'rendered-ties';xml=ET.parse(folder/'display.musicxml');mei=ET.parse(folder/'display.mei');notes=read(xml.getroot());p=json.loads((out/'cached-complete-mendelssohn/document-tie-plan.json').read_text())['proposals'][0];ids=[notes[p[k+'_ordinal']]['node'].get('id')for k in ['start','stop']];ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';links=[n for n in mei.findall('.//m:tie',ns)if n.get('startid')=='#'+ids[0]and n.get('endid')=='#'+ids[1]];assert len(links)==1
endpoints=[next(n for n in mei.findall('.//m:note',ns)if n.get(xmlid)==i)for i in ids];assert all(n.get('pname')=='e'and n.get('oct')=='2'for n in endpoints);measure_ids=[]
for m in mei.findall('.//m:measure',ns):
    if any(n.get(xmlid)in ids for n in m.findall('.//m:note',ns)):measure_ids.append({'number':m.get('n'),'id':m.get(xmlid)})
assert len(measure_ids)==2
result={'all_passed':True,'cross_page_tie_visible_link_retained':True,'tie_endpoint_ids':ids,'tie_element':dict(links[0].attrib),'two_endpoint_source_pitch_octave_preserved':True,'measure_ids':measure_ids,'whole_expression_layout_not_certified':True};(out/'render-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
