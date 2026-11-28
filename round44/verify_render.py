import argparse,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--render-dir',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read as temporal
from source_counterstem_export import marks_for
from source_paired_export import source_beam_marks
load=lambda p:json.loads(Path(p).read_text());ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';display=ET.parse(args.render_dir/'display.musicxml');mei=ET.parse(args.render_dir/'display.mei');allnotes=temporal(display.getroot());divisions=int(display.findtext('part/measure/attributes/divisions'));mns={'s':'http://www.w3.org/2000/svg'};svgs=[ET.parse(p)for p in args.render_dir.glob('page-*.svg')];checks=[]
plans=[(42,load(ROOT/'round42/plan.json')['proposals'][0]),(44,load(ROOT/'round44/counterstem-plan-v3.json')['proposals'][0])]
for label,p in plans:
 mi=p['measure'];notes=[n for n in allnotes if n['measure']==mi];expected={n['node'].get('id'):{k:n[k]for k in ['staff','voice','onset','duration','step','alter','octave']}for n in notes};ordinal_to_id={}
 for r in p['source_rows']:
  pitch=r.get('new_pitch',[r['source_note'][k]for k in ['step','alter','octave']]);matches=[n for n in notes if n['staff']==r['staff']and n['voice']==str(r['role']+1)and n['onset']==r['onset']and n['duration']==r['duration']and[n[k]for k in ['step','alter','octave']]==pitch];assert len(matches)==1;ordinal_to_id[r['ordinal']]=matches[0]['node'].get('id')
 marks=marks_for(p)if label==44 else source_beam_marks(p);open_groups={};expected_groups=set()
 for r in sorted(p['source_rows'],key=lambda r:(F(r['onset']),r['role'])):
  text=marks[r['ordinal']].get(1);key=(r['role'],r['staff'])
  if text=='begin':open_groups[key]=[ordinal_to_id[r['ordinal']]]
  elif text in ['continue','end']:
   group=open_groups[key];group.append(ordinal_to_id[r['ordinal']])
   if text=='end':expected_groups.add(tuple(group));del open_groups[key]
 assert not open_groups
 measure=mei.findall('.//m:measure',ns)[mi-1];observed={};groups=[];clefs=[];beam_by_notes={}
 for staff in measure.findall('m:staff',ns):
  for layer in staff.findall('m:layer',ns):
   cursor=F(0)
   for node in layer.iter():
    kind=node.tag.split('}')[-1]
    if kind=='clef'and node.get('shape'):clefs.append({'staff':staff.get('n'),'onset':str(cursor),'sign':node.get('shape'),'line':node.get('line')})
    if kind not in ['note','rest','space','mRest']or node.get('dur.ppq')is None:continue
    duration=F(int(node.get('dur.ppq')),divisions)
    if kind=='note':
     accidental=node.get('accid.ges',node.get('accid'));child=node.find('m:accid',ns)
     if accidental is None and child is not None:accidental=child.get('accid.ges',child.get('accid'))
     alter={None:0,'n':0,'s':1,'f':-1,'ss':2,'x':2,'ff':-2}[accidental];observed[node.get(xmlid)]={'staff':node.get('staff',staff.get('n')),'voice':layer.get('n'),'onset':str(cursor),'duration':str(duration),'step':node.get('pname').upper(),'alter':alter,'octave':int(node.get('oct'))}
    cursor+=duration
   for beam in layer.findall('.//m:beam',ns):
    ids=tuple(n.get(xmlid)for n in beam.findall('.//m:note',ns));groups.append(ids);beam_by_notes[ids]=beam.get(xmlid)
 assert observed==expected,{'source_label':label,'differences':[(k,v,observed.get(k))for k,v in expected.items()if v!=observed.get(k)]};assert set(groups)==expected_groups
 row={'source_label':label,'all_notes_time_pitch_alter_staff_voice_equal':True,'notes':len(notes),'actual_source_beam_groups_equal':True,'beam_groups':len(groups),'timed_rendered_clefs':clefs}
 if label==44:
  assert any(c=={'staff':'1','onset':'2','sign':'G','line':'2'}for c in clefs)
  for hook in p['source_hooks']:
   ident=ordinal_to_id[hook['ordinal']];members=next(ids for ids in groups if ident in ids);beamid=beam_by_notes[members];elements=[n for svg in svgs for n in svg.iter()if n.get('id')==beamid];assert len(elements)==1;polygons=elements[0].findall('.//s:polygon',mns);extents=[]
   for poly in polygons:
    coords=[float(t)for t in poly.get('points').replace(',',' ').split()];xs=coords[::2];extents.append((min(xs),max(xs)))
   assert len(extents)==2;long,short=sorted(extents,key=lambda p:p[1]-p[0],reverse=True);assert short[1]-short[0]<.45*(long[1]-long[0])and abs(short[1]-long[1])<3;row['actual_SVG_backward_hook_two_polygons_right_aligned']=True;row['SVG_primary_and_hook_x_extents']=extents
 checks.append(row)
result={'all_passed':True,'measures':checks,'source_musicxml_not_modified':True,'full_layout_certified':False,'known_crossstaff_stem_placement_difference':True,'rendering_does_not_add_recognition_accuracy_evidence':True};args.out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
