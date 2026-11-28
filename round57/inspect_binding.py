import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_clock import complete_lengths
from source_counterstem_clock import unique_matching
b=json.loads((ROOT/'round57/bar18-diagnosis.json').read_text());c=b['source'];rows=[r for r in c['rows']if r['id']!='h41'];models=[(i,n)for i,n in enumerate(b['baseline'])if not n['grace']];u=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text())['proposals'][0]['unit'];attacks=[a for a in c['attacks']if 'h41'not in a['heads']];lengths,proof=complete_lengths(attacks,u);options={i:[r['id']for r in rows if(r['step'],r['octave'])==(n['step'],n['octave'])and r['value']['type']in n['xml']and abs(r['x']-n['token']['image_coordinates'][0])<2*u and abs(r['head']['center'][1]-n['token']['image_coordinates'][1])<6*u]for i,n in models};out={'lengths':[(str(l),q)for l,q in lengths],'length_proof':proof,'options':options,'unique':unique_matching({i:v for i,v in options.items()if v})};(ROOT/'round57/binding-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
