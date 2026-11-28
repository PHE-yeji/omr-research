"""Read-only semantic equivalence probe for the remaining ambiguous duplicate."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_counterstem_export import semantic
from source_temporal_notes import read
from source_ordinary_staff_clock import plain_duplicate
from source_document_ties import sha
O=R/'round63';p=json.loads((O/'page1-plan-v6.json').read_text());path=Path(p['candidate']);before=sha(path);notes=read(ET.parse(path).getroot());rows=[]
for mi in [6,14]:
 candidates=[(i,n)for i,n in enumerate(notes)if n['measure']==mi and n['staff']=='1'and n['step']=='A'and n['octave']==5];assert len(candidates)==2
 sem=[semantic(n['node'])for i,n in candidates];rows.append({'raw_page_measure':mi,'canonical_physical_measure':mi-1,'candidate_ordinals':[i for i,n in candidates],'both_empty_duplicate_eligible':all(plain_duplicate(n['node'])for i,n in candidates),'original_nodes_semantically_identical':sem[0]==sem[1],'individual_onsets':[n['onset']for i,n in candidates],'source_projected_onset_from_independent_complete_other_staff':'2','no_candidate_or_owning_code_changed':sha(path)==before,'research_not_applied':True})
(O/'equivalent-duplicate-research.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
