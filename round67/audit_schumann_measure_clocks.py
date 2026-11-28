"""Read-only diagnosis on already consumed Schumann development data."""
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path.insert(0,str(R/'experimental'))
from source_verified_tie_order import sequence

paths={'reference':R/'round47/evaluation-only-publisher.musicxml','candidate':O/'cached-complete-schumann/candidate.musicxml'};data={}
for label,path in paths.items():
 root=ET.parse(path).getroot();notes,measures=sequence(root);rows=[]
 for key,m in measures.items():
  end=max((F(q['onset'])+F(q['duration'])for q in m['events']),default=F(0));ties=[q for q in m['events']if q['node'].find('tie')is not None];rows.append({'part':key[0],'measure_index':key[1],'attributes':m['node'].attrib,'declared_clock_length':m['length'],'max_actual_written_endpoint':str(end),'valid_linear_clock':m['valid'],'repeat_or_ending':m['repeat_jump_or_ending'],'timed_events':len(m['events']),'tie_nodes':len(ties),'tie_tags':sum(len(q['node'].findall('tie'))for q in ties)})
 data[label]=rows
rows=[]
for ref,actual in zip(data['reference'],data['candidate']):
 if any(ref[k]!=actual[k]for k in ['max_actual_written_endpoint','declared_clock_length','valid_linear_clock','repeat_or_ending','tie_nodes','tie_tags']):rows.append({'measure_index':ref['measure_index'],'reference':ref,'candidate':actual})
out={'reference_consumed_development_only':True,'no_candidate_or_inference_input_changed':True,'rows':data,'different_measures':rows};(O/'schumann-measure-clock-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(rows,indent=2))
