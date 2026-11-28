"""Read-only candidate/source notation inventory; no evaluation reference."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round66';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
from score_mapping import align

manifest=json.loads((R/'round65/actual-complete-satie/manifest.json').read_text());records=[]
for row in manifest['pages']:
    case=Path(row['case']);root=ET.parse(row['candidate_before_document_context']).getroot();notes=read(root);base,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject
    for i,n in enumerate(notes):
        tie=n['node'].findall('tie');slurs=n['node'].findall('notations/slur');tied=n['node'].findall('notations/tied')
        if not(tie or slurs or tied):continue
        same=[(j,b)for j,b in enumerate(base)if all(b[k]==n[k]for k in ['measure','staff','step','alter','octave','duration'])]
        records.append({'page':row['page'],'ordinal':i,'note':{k:n[k]for k in ['measure','staff','voice','step','alter','octave','onset','duration']},'tie':[q.attrib for q in tie],'slurs':[q.attrib for q in slurs],'tied':[q.attrib for q in tied],'possible_baseline_identities':[{'ordinal':j,'token':b['token']}for j,b in same]})
(O/'internal-tie-source-inventory.json').write_text(json.dumps(records,indent=2));print(json.dumps([{k:v for k,v in q.items()if k!='possible_baseline_identities'}for q in records],indent=2))
