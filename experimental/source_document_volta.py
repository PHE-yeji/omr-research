"""Read complete ending brackets across ordered systems and PDF pages.

No endpoint comes from expected playback, title, bar count or reference XML.
Each continuation must have the complete independently read parenthesized
number and an actual uninterrupted bracket ending at a measured barline.
"""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_meter_context import validate_sources
from source_document_ties import sha
from source_counterstem_export import semantic
from source_volta_continuation_shapes import read as brackets
from score_mapping import align
from octave_lines import staff_lines
from homr_xml_boundaries import repair_tree

def piece_spans(system,piece):
 u=system['unit'];x,y,w,h=piece['box'];end=x+w-1;spans=system['spans'];bars=system['bars'];first=[];last=[]
 for i,s in enumerate(spans):
  left,right=bars[s['left_boundary']],bars[s['right_boundary']]
  if piece['label']['parenthesized']:
   if i==0 and left['max_x']-.65*u<=x<right['min_x']and s['source_points']and x<min(p[0]for p in s['source_points'])+.6*u:first.append(i)
  elif min(abs(x-left[k])for k in ['min_x','max_x'])<.65*u:first.append(i)
  if min(abs(end-right[k])for k in ['min_x','max_x'])<.65*u:last.append(i)
 if len(first)!=1 or len(last)!=1 or first[0]>last[0]:return None
 selected=spans[first[0]:last[0]+1];values=[]
 for s in selected:
  if len(s['votes'])<2 or len(set(s['votes']))!=1:return None
  values.append(s['votes'][0])
 if values!=list(range(values[0],values[-1]+1)):return None
 return {'measures':values,'source_spans':selected,'end_boundary':bars[selected[-1]['right_boundary']],'ends_at_system_right':selected[-1]['right_boundary']==len(bars)-1}

def terminal_bar(boundary,u):
 rr=boundary['members']
 if len(rr)!=2 or any(q['support']<.97 for q in rr):return False
 widths=[q['source_box'][2]for q in rr];gap=rr[1]['source_box'][0]-(rr[0]['source_box'][0]+widths[0])
 return .05*u<=widths[0]<.3*u and .3*u<widths[1]<.8*u and .15*u<gap<1.3*u

def plan(pages,candidate):
 pages=copy.deepcopy(pages)
 for row in pages:row['xml_boundary_measure_map']={str(k):v for k,v in row['xml_boundary_measure_map'].items()}
 candidate=Path(candidate).resolve();document=validate_sources(pages);root=ET.parse(candidate).getroot();inputs={candidate};result={'proposals':[],'review':[],'pages':pages,'candidate':str(candidate),'candidate_sha256':sha(candidate),'source_document':document,'reference_used':False}
 if len(root.findall('part'))!=1:return result
 offsets={};offset=0;expected=None
 for row in pages:
  rr=ET.parse(row['candidate']).getroot()
  if len(rr.findall('part'))!=1:return result
  if expected is None:expected=copy.deepcopy(rr);expected.find('part')[:]=[]
  offsets[row['page']]=offset
  for m in rr.findall('part/measure'):
   offset+=1;n=copy.deepcopy(m);n.set('number',str(offset));expected.find('part').append(n)
 assert semantic(expected)==semantic(root),'Assembled candidate differs from complete ordered pages'
 mm=root.findall('part/measure');starts=[]
 for mi,m in enumerate(mm,1):
  for e in m.findall('barline/ending'):
   number=e.get('number','')
   if e.get('type')!='start'or not number.isdigit()or not 2<=int(number)<=9:continue
   if any(q.get('number')==number and q.get('type')in ['stop','discontinue']for m2 in mm[mi-1:]for q in m2.findall('barline/ending')):continue
   previous=mm[mi-2]if mi>1 else None
   if previous is None or not any(q.get('number')==str(int(number)-1)and q.get('type')in ['stop','discontinue']for q in previous.findall('barline/ending'))or previous.find('barline/repeat[@direction="backward"]')is None:continue
   starts.append({'measure':mi,'number':number})
 if not starts:return result
 systems=[]
 for row in pages:
  case=Path(row['case']);paths=[Path(row['candidate']),case/'source.png',case/'source.musicxml',case/'tokens.json',case/'segmentation.json',case.parent/'manifest.json'];inputs.update(paths);manifest=json.loads((case.parent/'manifest.json').read_text());inputs.add(Path(manifest['source']))
  g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());tt=json.loads((case/'tokens.json').read_text());base,reject=align(ET.parse(case/'source.musicxml').getroot(),tt)
  if reject:result['review'].append({'page':row['page'],'reason':'baseline_generator_identity_not_exact'});return result
  mapping=repair_tree(ET.parse(case/'source.musicxml').getroot(),homr_forward_repeat_convention=True)[1]['measure_maps'][1]
  if {str(k):v for k,v in mapping.items()}!=row['xml_boundary_measure_map']:result['review'].append({'page':row['page'],'reason':'source_boundary_map_not_exact_replay'});return result
  for si in range(0,len(seg['staffs'])-1,2):
   evidence=brackets(g,seg['staffs'][si],seg['staffs'][si+1]);bars=evidence['bars'];spans=[];u=evidence['unit']
   for j,(a,b)in enumerate(zip(bars,bars[1:])):
    if b['min_x']-a['max_x']<2*u:continue
    votes=[];points=[]
    for n in base:
     point=n['token'].get('image_coordinates')
     if point is None:continue
     xx,yy=point;eligible=[k for k in range(len(seg['staffs']))if k%2==int(n['staff'])-1];nearest=min(eligible,key=lambda k:abs(np.mean(staff_lines(seg['staffs'][k],xx))-yy))
     if nearest//2==si//2 and a['max_x']<xx<b['min_x']:
      mapped=row['xml_boundary_measure_map'].get(str(n['measure']))
      if mapped is None:continue
      votes.append(offsets[row['page']]+mapped);points.append(point)
    spans.append({'left_boundary':j,'right_boundary':j+1,'votes':votes,'source_points':points})
   systems.append({'page':row['page'],'staff_index':si,'unit':u,'rows':evidence['rows'],'bars':bars,'spans':spans})
 for start in starts:
  options=[]
  for i,system in enumerate(systems):
   for p in system['rows']:
    if not p['label']['accepted']or p['label']['number']!=start['number']or p['label']['parenthesized']or p['left_hook_support']<.8 or p['right_hook_support']>.3 or not p['source_line_continuous']:continue
    span=piece_spans(system,p)
    if span and span['measures'][0]==start['measure']:options.append((i,p,span))
  if len(options)!=1:result['review'].append({**start,'reason':'unique_actual_bracket_start_not_proved'});continue
  i,p,span=options[0];chain=[];valid=True
  while True:
   system=systems[i];chain.append({'page':system['page'],'staff_index':system['staff_index'],'piece':p,'span':span});end=span['measures'][-1]
   # Only the preexisting start is permitted inside this new closing span.
   if end>len(mm)or any(m.findall('barline/ending')for m in mm[start['measure']:end]):valid=False;break
   if not span['ends_at_system_right']:
    ending_type='discontinue'if p['right_hook_support']<.3 else'stop'if p['right_hook_support']>.8 else None
    if ending_type is None:valid=False
    break
   if i==len(systems)-1:
    valid=end==len(mm)and terminal_bar(span['end_boundary'],system['unit']);ending_type='discontinue'if p['right_hook_support']<.3 else'stop'if p['right_hook_support']>.8 else None
    valid=valid and ending_type is not None;break
   i+=1;nextsys=systems[i];choices=[]
   for q in nextsys['rows']:
    if not q['label']['accepted']or q['label']['number']!=start['number']or not q['label']['parenthesized']or q['left_hook_support']>.3 or not q['source_line_continuous']:continue
    ss=piece_spans(nextsys,q)
    if ss and ss['measures'][0]==end+1:choices.append((q,ss))
   if len(choices)!=1:valid=False;break
   p,span=choices[0]
  if not valid:result['review'].append({**start,'reason':'complete_same_number_continuation_and_source_endpoint_not_proved','partial_chain':chain});continue
  if len(chain)<2:continue
  if mm[end-1].find('barline[@location="right"]/ending')is not None:continue
  result['proposals'].append({'start_measure':start['measure'],'end_measure':end,'ending_number':start['number'],'type':ending_type,'source_chain':chain,'source_clock_or_note_values_changed':False,'all_continuation_labels_independently_read':True,'terminal_double_bar_proved':end==len(mm),'reference_used':False})
 result['source_inputs']=[{'path':str(p.resolve()),'sha256':sha(p)}for p in sorted(inputs)]
 return result
