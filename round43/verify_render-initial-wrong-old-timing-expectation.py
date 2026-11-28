import json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round43/voice-final';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id'
plan=json.loads((ROOT/'round42/plan.json').read_text())['proposals'][0];rows=plan['source_rows'];marks={r['ordinal']:r for r in rows}
def inspect(path):
 source=ET.parse(path.parent/'display.musicxml');allnodes=source.findall('part/measure/note');notes=[n for n in read(source.getroot())if n['measure']==9];expected={n['node'].get('id'):{k:n[k]for k in ['staff','voice','onset','duration','step','octave']}for n in notes}
 # Baseline ordinal IDs differ from displayed global note IDs because rests exist.
 ordinal_to_id={r['ordinal']:next(n['node'].get('id')for n in notes if n['voice']==str(r['role']+1)and n['onset']==r['onset']and n['staff']==r['staff'])for r in rows}
 expected_groups=set();perlevel={}
 from source_paired_export import source_beam_marks
 mm=source_beam_marks(plan)
 for r in sorted(rows,key=lambda r:F(r['onset'])):
  text=mm[r['ordinal']].get(1)
  if text=='begin':perlevel[(r['role'],r['staff'])]=[ordinal_to_id[r['ordinal']]]
  elif text in ['continue','end']:
   group=perlevel[(r['role'],r['staff'])];group.append(ordinal_to_id[r['ordinal']])
   if text=='end':expected_groups.add(tuple(group))
 measure=ET.parse(path).findall('.//m:measure',ns)[8];observed={};groups=[]
 for staff in measure.findall('m:staff',ns):
  for layer in staff.findall('m:layer',ns):
   cursor=F(0)
   for node in layer.iter():
    kind=node.tag.split('}')[-1]
    if kind not in ['note','rest','space','mRest']:continue
    if 'dur.ppq'not in node.attrib:continue
    duration=F(int(node.get('dur.ppq')),4);ident=node.get(xmlid)
    if kind=='note':observed[ident]={'staff':node.get('staff',staff.get('n')),'voice':layer.get('n'),'onset':str(cursor),'duration':str(duration),'step':node.get('pname').upper(),'octave':int(node.get('oct'))}
    cursor+=duration
   for beam in layer.findall('.//m:beam',ns):groups.append(tuple(n.get(xmlid)for n in beam.findall('.//m:note',ns)))
 return {'notes_equal':observed==expected,'expected_count':len(expected),'observed_count':len(observed),'beam_groups_equal':set(groups)==expected_groups,'expected_groups':sorted(expected_groups),'observed_groups':groups,'note_differences':[{'id':k,'expected':expected[k],'observed':observed.get(k)}for k in expected if expected[k]!=observed.get(k)]}
result=inspect(OUT/'rendered-final/display.mei');assert result['notes_equal']and result['beam_groups_equal'];old=inspect(ROOT/'round43/rendered-final/display.mei');assert not old['notes_equal']and not old['beam_groups_equal'];result.update(earlier_chronological_failure_preserved_and_detected=old,source42_rendering_review='No spurious long beam after voice-continuous serialization. Source beam membership and rendered MEI note clocks verified. Cross-staff stem placement differs from original engraving in first two paired figures; full layout not certified.',general_goal_complete=False);(OUT/'render-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k in ['notes_equal','expected_count','observed_count','beam_groups_equal']}))
