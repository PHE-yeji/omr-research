"""Read-only gate audit: do not lower source-owner ambiguity threshold."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
from score_mapping import align
from source_ordinary_staff_clock import plain_duplicate
O=R/'round63';p=json.loads((O/'page1-plan-v6.json').read_text());g=json.loads((O/'page1-inventory-v1.json').read_text());base,_=align(ET.parse(p['inference_inputs']['primary']).getroot(),json.loads(Path(p['inference_inputs']['tokens']).read_text()));current=read(ET.parse(p['candidate']).getroot());u=json.loads(Path(p['inference_inputs']['beam_graph']).read_text())['unit'];out=[]
for mi,staffs,left in [(6,[0,1],1405),(14,[2,3],1174)]:
 c=next(q for q in g['candidates']if q['staff_indices']==staffs and q['barlines'][0]['x']==left);r=next(r for r in c['rows']if r['step']=='A'and r['octave']==5);nn=[(i,n)for i,n in enumerate(base)if n['measure']==mi and(n['staff'],n['step'],n['octave'])==('1','A',5)];cost=lambda n:((n['token']['image_coordinates'][0]-r['x'])/u)**2+.2*((n['token']['image_coordinates'][1]-r['head']['center'][1])/u)**2;ranked=sorted([(i,n,cost(n))for i,n in nn],key=lambda x:x[2]);out.append({'raw_page_measure':mi,'source_head':r['head'],'costs':[{'baseline_ordinal':i,'cost':v,'token_point':n['token']['image_coordinates'],'chord':n['chord']}for i,n,v in ranked],'cost_margin':ranked[1][2]-ranked[0][2],'required_margin':.25,'original_source_pitch_clock_not_changed':True,'candidate_plain_nodes':[{'ordinal':i,'plain_duplicate':plain_duplicate(n['node'])}for i,n in enumerate(current)if n['measure']==mi and n['step']=='A'and n['octave']==5]})
(O/'remaining-duplicate-owner-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
