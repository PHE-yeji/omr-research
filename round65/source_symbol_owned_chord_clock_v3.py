"""Source-proved ordinary chord recovery and clocks, with no grace trigger."""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_symbol_owned_role_inventory_v2 import read as inventory
from source_anchored_partial_clock import derive
from source_staff_grid_prefix import extend
from source_temporal_notes import read
from source_ordinary_staff_clock import plain_duplicate,FIELDS
from source_actual_rests import events as rest_events,FIELDS as REST_FIELDS
from source_document_ties import sha
from score_mapping import align
from octave_lines import staff_lines
from source_legacy_header_key import read as header_key
from source_symbol_owned_sign_exclusion import read as exclude_sign
from normalize_musicxml import key_alter
from source_legacy_glyph_ownership import read as source_signs
sys.path.insert(0,str(Path(__file__).resolve().parent))

def vertical_inventory(g,staff,barlines,rows,u,lower=None,owned_glyphs=None):
 left,right=[b['x']for b in barlines];ys=staff_lines(staff,(left+right)/2);ybasis=staff_lines(lower,(left+right)/2)[-1]if lower else ys[-1];xa,xb=round(left+.3*u),round(right-.3*u);ya,yb=max(0,round(ys[0]-6*u)),min(g.shape[0],round(ybasis+6*u));ink=(g[ya:yb,xa:xb]<140).astype('uint8');opened=cv2.morphologyEx(cv2.dilate(ink,np.ones((1,3),np.uint8)),cv2.MORPH_OPEN,np.ones((round(2.4*u),1),np.uint8));_,_,stats,_=cv2.connectedComponentsWithStats(opened);groups=[]
 for r in rows:
  s=r['value']['stem']
  if s is None:continue
  found=[q for q in groups if q['direction']==s['direction']and abs(q['x']-s['x'])<.18*u and abs(q['free_y']-s['free_y'])<.2*u]
  if found:found[0]['rows'].append(r)
  else:groups.append({'x':s['x'],'free_y':s['free_y'],'direction':s['direction'],'rows':[r]})
 objects=[];owned=set();valid=True
 for x,y,w,h,area in stats[1:]:
  cx=xa+float(x+(w-1)/2);lo,hi=ya+int(y),ya+int(y+h);matches=[]
  for j,q in enumerate(groups):
   a,b=min([q['free_y']]+[r['head']['center'][1]for r in q['rows']]),max([q['free_y']]+[r['head']['center'][1]for r in q['rows']]);overlap=max(0,min(hi,b)-max(lo,a))
   if abs(cx-q['x'])<.25*u and overlap>.8*(b-a)and overlap>.75*h:matches.append(j)
  glyphs=[q for q in (owned_glyphs or [])if q['box'][0]-.2*u<=cx<=q['box'][0]+q['box'][2]+.2*u and lo>=q['box'][1]-.2*u and hi<=q['box'][1]+q['box'][3]+.2*u]
  boundary=bool(x==0 or y==0 or x+w>=ink.shape[1]or y+h>=ink.shape[0]);valid=valid and(len(matches)==1 and w<=.45*u or not matches and len(glyphs)==1)and not boundary;owned.update(matches);objects.append({'box':[xa+int(x),lo,int(w),int(h)],'physical_stem_group_indices':matches,'positive_other_glyphs':glyphs,'touches_boundary':boundary})
 valid=valid and owned==set(range(len(groups)));return {'accepted':bool(valid),'objects':objects,'source_group_members':[[r['id']for r in q['rows']]for q in groups],'reference_used':False}

def plan(image,primary,tokens,segmentation,beam_graph,candidate,permit_pitch_preserving_reflow=True):
 inputs={k:Path(v).resolve()for k,v in dict(image=image,primary=primary,tokens=tokens,segmentation=segmentation,beam_graph=beam_graph).items()};candidate=Path(candidate).resolve();proposals=[];review=[]
 def result():return {'proposals':proposals,'review':review,'inference_inputs':{k:str(v)for k,v in inputs.items()},'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs.values()],'candidate':str(candidate),'candidate_sha256':sha(candidate),'permit_pitch_preserving_reflow':permit_pitch_preserving_reflow,'reference_used':False}
 rawseg=json.loads(inputs['segmentation'].read_text())
 if not rawseg.get('mask_core_recovery',{}).get('removed_invalid_heads'):return result()
 g=cv2.imread(str(inputs['image']),0);seg,prefix=extend(g,rawseg);u=json.loads(inputs['beam_graph'].read_text())['unit'];tt=json.loads(inputs['tokens'].read_text());base,reject=align(ET.parse(inputs['primary']).getroot(),tt);root=ET.parse(candidate).getroot()
 if reject or len(root.findall('part'))!=1:return result()
 try:now=read(root)
 except ValueError:return result()
 search=[q['head']['center']for q in rawseg['mask_core_recovery']['removed_invalid_heads']];source=inventory(g,seg,tt,u,search_points=search);rests=rest_events(root)
 for c in source['candidates']:
  if c['issues']or not any(r['head'].get('hollow_cluster_proof')for r in c['rows'])or c['source_rails']:continue
  lb,rb=c['barlines'];sis=c['staff_indices'];rows=copy.deepcopy(c['rows']);lookup={r['id']:r for r in rows};model=[]
  for i,n in enumerate(base):
   pt=n['token'].get('image_coordinates')
   if pt is None or not lb['x']<pt[0]<rb['x']:continue
   eligible=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];near=min(eligible,key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],pt[0]))-pt[1]))
   if near in sis:model.append((i,n))
  measures={n['measure']for i,n in model}
  if len(measures)!=1:continue
  mi=next(iter(measures));current=[(i,n)for i,n in enumerate(now)if n['measure']==mi];baseline=[(i,n)for i,n in enumerate(base)if n['measure']==mi];sig=lambda n:(n['staff'],n['voice'],n['step'],n['alter'],n['octave'],n['grace'],n['node'].findtext('type'),len(n['node'].findall('dot')))
  if len(current)!=len(baseline)or any(n['grace']or n['node'].find('time-modification')is not None for i,n in current):continue
  binding={};valid=True
  for key in {(n['staff'],n['voice'])for i,n in baseline}:
   aa=[(i,n)for i,n in baseline if(n['staff'],n['voice'])==key];bb=[(i,n)for i,n in current if(n['staff'],n['voice'])==key]
   if [sig(n)for i,n in aa]!=[sig(n)for i,n in bb]:valid=False;break
   binding.update({i:j for(i,n),(j,q)in zip(aa,bb)})
  if not valid or len(binding)!=len(current):continue
  byhead=collections.defaultdict(list);valid=True;residual=[]
  for i,n in model:
   point=n['token']['image_coordinates'];options=[r for r in rows if(r['staff'],r['step'],r['octave'],r['value']['type'],r['value']['dots'])==(n['staff'],n['step'],n['octave'],n['node'].findtext('type'),len(n['node'].findall('dot')))and abs(r['x']-point[0])<3*u and abs(r['head']['center'][1]-point[1])<6*u]
   if not options:residual.append(i);continue
   if len(options)!=1:valid=False;break
   byhead[options[0]['id']].append(i)
  if not valid or len(model)!=len(baseline)or len(residual)>1:continue
  if residual:
   i=residual[0];n=base[i];point=n['token']['image_coordinates'];options=[r for r in rows if r['id']not in byhead and r['staff']==n['staff']and(r['value']['type'],r['value']['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))and abs(r['x']-point[0])<3*u and abs(r['head']['center'][1]-point[1])<6*u]
   if len(options)!=1 or n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:continue
   byhead[options[0]['id']].append(i)
  removed=[]
  for hid,indices in byhead.items():
   r=lookup[hid];cost=lambda i:((base[i]['token']['image_coordinates'][0]-r['x'])/u)**2+.2*((base[i]['token']['image_coordinates'][1]-r['head']['center'][1])/u)**2;ranked=sorted(indices,key=lambda i:(cost(i),i));winner=ranked[0]
   if len(ranked)>1:
    if len(ranked)!=2 or cost(ranked[1])-cost(winner)<.25 or any(not plain_duplicate(now[binding[i]]['node'])or base[i]['chord']for i in ranked)or len({sig(base[i])for i in ranked})!=1:valid=False;break
    removed.append({'removed_ordinal':binding[ranked[1]],'retained_ordinal':binding[winner],'actual_single_role':hid,'owner_costs':[cost(i)for i in ranked]})
   n=now[binding[winner]];r.update(ordinal=binding[winner],source_note={k:n[k]for k in FIELDS},source_token=base[winner]['token'],new_pitch=[r['step'],n['alter'],r['octave']])
  if not valid:continue
  missing=[r for r in rows if 'ordinal'not in r]
  if any(not r['head'].get('hollow_cluster_proof')for r in missing):continue
  clock=derive(c,u)
  if not clock['accepted']:review.append({'measure':mi,'reason':'source_clock_not_unique','projection_count':clock['distinct_clock_projections']});continue
  length=F(clock['solutions'][0]['length']);times=[t for m in root.findall('part/measure')[:mi]for t in m.findall('attributes/time')]
  if not times or not times[-1].findtext('beats','').isdigit()or times[-1].find('senza-misura')is not None or F(int(times[-1].findtext('beats'))*4,int(times[-1].findtext('beat-type')))!=length:continue
  keys=[];header_glyphs=[]
  for si in sis:
   staff=seg['staffs'][si];left=min(p['source_lines'][0][0]for p in staff['points']);headers=[p for p in source['clef_context']['by_staff'][si]if p['accepted']and p['source_x']<left+6*u];key=header_key(g,staff,headers[0],seg['heads'],u)if len(headers)==1 else None
   needs_key=True
   if (key is None or not key['accepted'])and needs_key:valid=False;break
   keys.append(key)
   header_glyphs.extend(headers)
   if key is not None and key['accepted']:header_glyphs.extend(key.get('source_glyphs',[]))
  if not valid:continue
  header_glyphs.extend(a['proof']['proof']for a in c['attacks']if a['rest'])
  vertical=[vertical_inventory(g,seg['staffs'][sis[0]],c['barlines'],rows,u,seg['staffs'][sis[1]],header_glyphs)]
  if any(not q['accepted']for q in vertical):review.append({'measure':mi,'reason':'unowned_actual_stem','proof':vertical,'key_proofs':keys});continue
  assignments=[]
  for solution in clock['solutions']:
   streams=[];voices=set();okay=True;rest_claimed=set()
   for ss in solution['streams']:
    votes=collections.Counter(lookup[h]['source_note']['voice']for a in ss for h in a['heads']if 'source_note'in lookup[h]);top=max(votes.values(),default=0);choices=[v for v,n in votes.items()if n==top and v not in voices]
    if len(choices)!=1:okay=False;break
    voice=choices[0];voices.add(voice);attacks=copy.deepcopy(ss)
    for a in attacks:
     a['voice']=voice
     if a['rest']:
      matches=[r for r in rests[mi]if r['index']not in rest_claimed and(r['staff'],r['voice'],r['type'],r['dots'],r['duration'])==(a['staff'],voice,a['type'],a['dots'],a['duration'])]
      if len(matches)!=1:okay=False;break
      r=matches[0];rest_claimed.add(r['index']);a['binding']={'current_rest_index':r['index'],'source_model_rest':{k:r[k]for k in REST_FIELDS},'proof':a['proof']['proof']}
    streams.append({'voice':voice,'staff':ss[0]['staff'],'attacks':attacks})
   if okay and rest_claimed=={r['index']for r in rests[mi]}:assignments.append(streams)
  unique={json.dumps(q,sort_keys=True):q for q in assignments}
  if len(unique)!=1:review.append({'measure':mi,'reason':'source_voice_and_rest_assignment_not_unique'});continue
  streams=next(iter(unique.values()))
  for stream in streams:
   for a in stream['attacks']:
    for h in a['heads']:lookup[h].update(voice=stream['voice'],onset=a['onset'],attack_id=a['id'])
  for r in rows:
   if 'ordinal'not in r:continue
   n=now[r['ordinal']]
   if r['duration']!=n['duration']:valid=False;break
   if any(r[k]!=n[k]for k in ['voice','onset','staff'])and(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None):valid=False;break
  if not valid:continue
  keys=[]
  for si in sis:
   staff=seg['staffs'][si];left=min(p['source_lines'][0][0]for p in staff['points']);headers=[p for p in source['clef_context']['by_staff'][si]if p['accepted']and p['source_x']<left+6*u];key=header_key(g,staff,headers[0],seg['heads'],u)if len(headers)==1 else None
   if key is None or not key['accepted']:valid=False;break
   values=[int(k.findtext('fifths'))for m in root.findall('part/measure')[:mi]for k in m.findall('attributes/key')if k.get('number',str(sis.index(si)+1))==str(sis.index(si)+1)]
   if not values or values[-1]!=key['fifths']:valid=False;break
   keys.append(key)
  if not valid:continue
  explicit=source_signs(g,[{'measure':mi,'heads':[{'head_id':i,'center':r['head']['center'],'staff':r['staff']}for i,r in enumerate(rows)]}],u,{i:lb['x']+.15*u for i,r in enumerate(rows)})
  for j,r in enumerate(rows):
   key=keys[int(r['staff'])-1];sign=explicit.get(j)
   if 'source_note'in r and (r['step'],r['octave'])==(r['source_note']['step'],r['source_note']['octave'])and (sign is None or sign['alter']==r['source_note']['alter']):continue
   if sign is not None:
    if sign.get('cancellation_prefix_glyphs'):valid=False;break
    alter=sign['alter'];proof={'source_key':key,'explicit_source_sign':sign}
   else:
    prior=[q for q in rows if q['id']!=r['id']and q['staff']==r['staff']and(q['step'],q['octave'])==(r['step'],r['octave'])and F(q['onset'])<F(r['onset'])]
    if prior:valid=False;break
    absent=exclude_sign(g,r['head'],seg['staffs'][r['staff_index']],u,lb['x'],rows,list(explicit.values()))
    if absent is None or not absent['accepted']:valid=False;break
    alter=key_alter(r['step'],key['fifths']);proof={'source_key':key,'all_supported_source_signs_excluded':absent,'no_prior_source_same_pitch_attack':True}
   r.update(new_pitch=[r['step'],alter,r['octave']],pitch_proof=proof)
   if 'source_note'in r and r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]:
    n=now[r['ordinal']]
    if n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:valid=False;break
  if not valid:continue
  for r in missing:
   attack=next(a for s in streams for a in s['attacks']if r['id']in a['heads']);peers=[lookup[h]for h in attack['heads']if 'ordinal'in lookup[h]]
   if not peers or any((q['source_note']['voice'],q['source_note']['onset'],q['source_note']['duration'])!=(r['voice'],r['onset'],r['duration'])for q in peers):valid=False;break
   if any(q['id']!=r['id']and q['staff']==r['staff']and(q['step'],q['octave'])==(r['step'],r['octave'])and F(q['onset'])<F(r['onset'])for q in rows):valid=False;break
   r.update(ordinal=None,source_note=None);r['pitch_proof']['existing_chord_peer_ids']=[q['id']for q in peers]
   neighbors=[n for n in now if n['staff']==r['staff']and n['voice']==r['voice']and abs(n['measure']-mi)<=1 and[n[k]for k in ['step','alter','octave']]==r['new_pitch']]
   if any(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None for n in neighbors):valid=False;break
  if not valid:continue
  if not missing and not removed and not any(r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]or any(r[k]!=r['source_note'][k]for k in ['onset','voice','staff'])for r in rows):continue
  pitch_preserved=not missing and all(r['new_pitch']==[r['source_note'][k]for k in ['step','alter','octave']]for r in rows)
  # Source-proved retained pitch corrections are explicit in every row.
  proposals.append({'measure':mi,'unit':u,'bar_length':str(length),'source_rows':rows,'source_streams':streams,'source_rails':[],'source_full_beam_groups':[],'source_meters':[],'missing_ids':[r['id']for r in missing],'removed_duplicate_nodes':removed,'source_clock_proof':clock,'source_barlines':c['barlines'],'independent_vertical_inventory':vertical,'existing_model_note_count_retained':not removed,'all_physical_heads_and_stem_chords_complete':True,'all_existing_written_values_preserved':True,'all_removed_original_regions_resolved_in_this_bar':True,'header_key_proof_required_for_any_new_pitch':True,'all_retained_pitches_exactly_preserved':pitch_preserved,'reference_used':False})
 return result()
