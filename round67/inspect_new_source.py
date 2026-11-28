"""Find publisher download locations without reading a symbolic reference."""
import json
import re
from pathlib import Path

import requests

R=Path(__file__).resolve().parents[1];O=R/'round67';url='https://noctavepiano.com/partitions/liszt-liebestraum-3/';r=requests.get(url,timeout=40);links=re.findall(r'''(?:href|src)=["']([^"']+)["']''',r.text);downloads=[p for p in links if any(s in p.lower()for s in ['.pdf','.mscz','.mxl','.musicxml','github'])];out={'page':url,'status':r.status_code,'download_links':downloads,'reference_score_not_downloaded_or_read':True};(O/'new-score-source-locations.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
