import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
from score_mapping import align
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text())['pages'][0];root=ET.parse(m['candidate_before_document_context']).getroot();base,_=align(ET.parse(Path(m['case'])/'source.musicxml').getroot(),json.loads((Path(m['case'])/'tokens.json').read_text()));now=read(root);out=[]
for mi in [11,15]:
    nn=[(i,n)for i,n in enumerate(now)if n['measure']==mi];pp=[(i,n)for i,n in enumerate(base)if n['measure']==mi];record={'measure':mi,'current':[{'ordinal':i,**{k:n[k]for k in ['staff','voice','onset','duration','step','alter','octave','grace','chord']},'xml':ET.tostring(n['node']).decode()}for i,n in nn],'baseline':[{'ordinal':i,**{k:v for k,v in n.items()if k!='node'}}for i,n in pp]};out.append(record);print(json.dumps(record,indent=2),flush=True)
(ROOT/'round58/model-ownership-diagnosis.json').write_text(json.dumps(out,indent=2))
