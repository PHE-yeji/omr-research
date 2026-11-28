"""Collect three independent production source-inference partitions."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];parts=[json.loads((ROOT/f'round27/production-source-shard{i}/results.json').read_text())for i in range(3)]
assert all(p['completed']==p['total']==11 for p in parts);rows=[r for p in parts for r in p['rows']];assert len(rows)==33 and len({r['case']for r in rows})==33
assert not any(r.get('error')or r['proposals']or r['applied']or not r['byte_identical']for r in rows)
result={'rows':sorted(rows,key=lambda r:r['case']),'completed':33,'total':33,'all_actual_production_source_inference':True,'parallel_partitions':3,'all_byte_identical':True,'whole_page_accuracy_claimed':False};(ROOT/'round27/production-source-results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
