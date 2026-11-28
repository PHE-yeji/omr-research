"""Compare existing XML duration with its own printed type/dots/tuplet value."""
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
VALUES={'maxima':F(32),'long':F(16),'breve':F(8),'whole':F(4),'half':F(2),'quarter':F(1),'eighth':F(1,2),'16th':F(1,4),'32nd':F(1,8),'64th':F(1,16),'128th':F(1,32),'256th':F(1,64)}
rows=[]
for name,path in [('reference',R/'round47/evaluation-only-publisher.musicxml'),('candidate',O/'cached-complete-schumann/candidate.musicxml')]:
 notes=read(ET.parse(path).getroot());bad=[]
 for i,n in enumerate(notes):
  node=n['node'];kind=node.findtext('type');dots=len(node.findall('dot'));tm=node.find('time-modification')
  if n['grace']or kind not in VALUES:continue
  duration=VALUES[kind]*sum((F(1,2**j)for j in range(dots+1)),F(0));actual=normal=None
  if tm is not None:actual=int(tm.findtext('actual-notes'));normal=int(tm.findtext('normal-notes'));duration*=F(normal,actual)
  if duration!=F(n['duration']):bad.append({'ordinal':i,'note':{k:n[k]for k in ['measure','staff','voice','onset','duration','step','alter','octave']},'type':kind,'dot_count':dots,'actual_notes':actual,'normal_notes':normal,'duration_from_type_dots_tuplet':str(duration),'node_xml':ET.tostring(node,encoding='unicode')})
 rows.append({'name':name,'total_pitched_notes':len(notes),'inconsistent_notes':bad})
(O/'written-duration-consistency-diagnosis.json').write_text(json.dumps({'rows':rows,'candidate_not_changed':True,'reference_consumed_development_only':True},indent=2));print(json.dumps([{'name':q['name'],'inconsistent_notes':[{k:v for k,v in r.items()if k!='node_xml'}for r in q['inconsistent_notes']]}for q in rows],indent=2))
