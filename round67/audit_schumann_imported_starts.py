"""Locate the first whole-work timing drift in the independent importer."""
import collections
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

import verovio

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
paths={'reference':R/'round47/evaluation-only-publisher.musicxml','candidate':O/'cached-complete-schumann/candidate.musicxml'};data={}
for label,path in paths.items():
 root=ET.parse(path).getroot();notes=read(root);lookup={}
 for i,n in enumerate(notes):
  key=f'imported-{label}-{i}';n['node'].set('id',key);lookup[key]=n
 kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(ET.tostring(root,encoding='unicode'));starts=collections.defaultdict(list)
 for moment in kit.renderToTimemap():
  for key in moment.get('on',[]):
   if key in lookup:starts[key].append(str(F(moment['qstamp']).limit_denominator(10080)))
 rows=[]
 for mi,m in enumerate(root.findall('part/measure'),1):
  ons=[F(t)for key,n in lookup.items()if n['measure']==mi and not n['grace']for t in starts.get(key,[])];rows.append({'measure':mi,'first_actual_attack':str(min(ons))if ons else None,'last_actual_attack':str(max(ons))if ons else None,'source_note_count':sum(n['measure']==mi for n in notes),'imported_attack_count':len(ons)})
 data[label]={'rows':rows,'notes':[{'identity':{k:n[k]for k in ['measure','staff','voice','onset','duration','step','alter','octave','grace']},'imported_onsets':starts.get(key,[]),'node_xml':ET.tostring(n['node'],encoding='unicode')}for key,n in lookup.items()]}
differences=[{'measure':a['measure'],'reference_first':a['first_actual_attack'],'candidate_first':b['first_actual_attack'],'reference_last':a['last_actual_attack'],'candidate_last':b['last_actual_attack']}for a,b in zip(data['reference']['rows'],data['candidate']['rows'])if a['first_actual_attack']!=b['first_actual_attack']or a['last_actual_attack']!=b['last_actual_attack']]
(O/'schumann-imported-starts-diagnosis.json').write_text(json.dumps({'data':data,'different_measures':differences,'source_or_candidate_not_modified':True,'reference_consumed_diagnosis_only':True},indent=2));print(json.dumps(differences,indent=2))
