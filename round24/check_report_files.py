import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
targets=re.findall(r'(?:href|src)="([^"]+)"',(ROOT/'report.html').read_text(encoding='utf-8'))
missing=[p for p in targets if not p.startswith(('http','#'))and not(ROOT/p).exists()]
assert not missing,missing
print(json.dumps({'all_local_report_targets_exist':True,'target_count':len(targets)}))
