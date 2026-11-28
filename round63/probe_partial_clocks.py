import json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_anchored_partial_clock import derive
O=R/'round63';rows=[]
for page in [1,2]:
 p=json.loads((O/f'page{page}-inventory-v1.json').read_text());unit=19.044166359955852
 for c in p['candidates']:
  if c['issues']:continue
  d=derive(c,unit);rows.append({'page':page,'bounds':[b['x']for b in c['barlines']],'staffs':c['staff_indices'],'heads':len(c['rows']),'accepted':d['accepted'],'partial':d.get('partial_staff_anchored'),'projections':d['distinct_clock_projections'],'solutions':d['solutions']})
(O/'partial-clocks-v1.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{k:v for k,v in r.items()if k!='solutions'}for r in rows],indent=2))
