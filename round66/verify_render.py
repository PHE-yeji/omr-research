import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round66';sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
from source_actual_rests import events
directory=O/'rendered-complete-retained';xml=ET.parse(directory/'display.musicxml');mei=ET.parse(directory/'display.mei');ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';fields=['staff','voice','onset','duration','step','alter','octave','grace'];notes=read(xml.getroot());rests=events(xml.getroot());records=[];captures=[];division=1
for mi,xm in enumerate(xml.findall('part/measure'),1):
 for d in xm.findall('attributes/divisions'):division=int(d.text)
 if mi not in [46]:continue
 m=mei.findall('.//m:measure',ns)[mi-1];expected={n['node'].get('id'):{k:n[k]for k in fields}for n in notes if n['measure']==mi};actual={};actualrests=[]
 def note(n,staff,voice,onset,duration):
  acc=n.get('accid.ges',n.get('accid'));child=n.find('m:accid',ns)
  if acc is None and child is not None:acc=child.get('accid.ges',child.get('accid'))
  actual[n.get(xmlid)]={'staff':n.get('staff',staff),'voice':voice,'onset':str(onset),'duration':str(duration),'step':n.get('pname').upper(),'alter':{None:0,'n':0,'s':1,'f':-1,'ss':2,'ff':-2}[acc],'octave':int(n.get('oct')),'grace':n.get('grace')is not None}
 def walk(node,staff,voice,cursor):
  kind=node.tag.split('}')[-1]
  if kind in ['note','rest','space','mRest','chord']:
   duration=F(0)if node.get('grace')is not None else F(int(node.get('dur.ppq')),division)
   if kind=='note':note(node,staff,voice,cursor,duration)
   elif kind=='chord':
    for n in node.findall('m:note',ns):note(n,staff,voice,cursor,duration)
   elif kind=='rest':actualrests.append((staff,voice,str(cursor),str(duration)))
   elif kind!='space':raise ValueError('Unsupported whole-measure rest')
   return cursor+duration
  for child in node:cursor=walk(child,staff,voice,cursor)
  return cursor
 for staff in m.findall('m:staff',ns):
  for layer in staff.findall('m:layer',ns):walk(layer,staff.get('n'),layer.get('n'),F(0))
 assert expected==actual,(mi,expected,actual)
 assert collections.Counter(tuple(n[k]for k in ['staff','voice','onset','duration'])for n in rests[mi])==collections.Counter(actualrests)
 records.append({'measure':mi,'rendered_pitched_notes':len(actual),'all_pitch_staff_voice_onset_duration_equal':True,'all_source_rests_preserved':True});captures.append({'measure':mi,'measure_id':m.get(xmlid)})
(O/'render-verification.json').write_text(json.dumps({'all_passed':True,'records':records,'source_expression_layout_certified':False},indent=2));(O/'render-capture.json').write_text(json.dumps({'directory':str(directory),'measures':captures},indent=2));print(records)

