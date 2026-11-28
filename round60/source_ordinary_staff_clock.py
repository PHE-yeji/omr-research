"""Reconstruct complete ordinary physical staff streams, without reference time.

Every actual head/flag/beam/rest must be owned. Direction-consistent complete
streams and actual columns independently establish length. An overdecoded
duplicate may be removed only when a single actual stem role, unique best
pixel owner, complete source inventory and empty duplicate content prove it.
"""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_complete_role_inventory import read as inventory
from source_staff_grid_prefix import extend
from source_chord_partition import partition
from source_structural_beam_numerals import read as exclude_digits,actual_signs
from source_stem_chord_clock import numeric_groups
from source_temporal_notes import read
from source_counterstem_clock import unique_matching
from source_actual_rests import events as rest_events,bind as bind_rests
from source_clock import replay
from score_mapping import align
from source_document_ties import sha
from source_consensus_sign_exclusion import read as exclude_sign
from octave_lines import staff_lines
from source_extended_stem import stem as actual_stem
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']

def source_streams(c,rows,staff,u):
    lookup={r['id']:r for r in rows};attacks=[a for a in c['attacks']if a['staff']==staff];total=sum((F(a['duration'])for a in attacks),F(0));solutions=[]
    for n in range(1,5):
        length=total/n
        for streams in partition(attacks,length,u):
            flat=[a for s in streams for a in s]
            ownership={h:(j,i)for j,s in enumerate(streams)for i,a in enumerate(s)for h in a['heads']}
            connected=True
            for rail in c['source_rails']:
                hh=rail['source_role_ids']
                if not set(hh)<=set(lookup):continue
                positions=[ownership[h]for h in hh]
                if len({j for j,i in positions})!=1 or sorted(i for j,i in positions)!=list(range(min(i for j,i in positions),max(i for j,i in positions)+1)):connected=False;break
            if not connected:continue
            if any(abs(s[0]['column_x']-min(a['column_x']for a in flat))>.65*u for s in streams):continue
            if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a in flat for b in flat):continue
            valid=True
            for stream in streams:
                directions={lookup[h]['value']['stem']['direction']for a in stream for h in a['heads']if lookup[h]['value']['stem']is not None}
                if len(directions)!=1:valid=False;break
            if valid:solutions.append({'bar_length':str(length),'streams':streams})
    return solutions

def plain_duplicate(node):
    return not node.attrib and not any(c.tag not in ['pitch','duration','voice','type','dot','stem','staff','beam','notations']for c in node)and all(not len(n)and not n.attrib for n in node.findall('notations'))

def complete_vertical_inventory(gray,staff,barlines,rows,u):
    left,right=[b['x']for b in barlines];ys=staff_lines(staff,(left+right)/2);xa,xb=round(left+.3*u),round(right-.3*u);ya,yb=max(0,round(ys[0]-6*u)),min(gray.shape[0],round(ys[-1]+6*u))
    ink=(gray[ya:yb,xa:xb]<140).astype(np.uint8);opened=cv2.morphologyEx(cv2.dilate(ink,np.ones((1,3),np.uint8)),cv2.MORPH_OPEN,np.ones((round(2.4*u),1),np.uint8));_,_,stats,_=cv2.connectedComponentsWithStats(opened);objects=[];owned=set();valid=True
    for x,y,w,h,area in stats[1:]:
        cx=xa+float(x+(w-1)/2);low,high=ya+int(y),ya+int(y+h);matches=[]
        for r in rows:
            s=r['value']['stem']
            if s is None:continue
            a,b=sorted([s['head_y'],s['free_y']]);overlap=max(0,min(high,b)-max(low,a))
            if abs(cx-s['x'])<.25*u and overlap>.8*(b-a)and overlap>.75*h:matches.append(r['id'])
        boundary=bool(x==0 or y==0 or x+w>=ink.shape[1]or y+h>=ink.shape[0])
        if len(matches)!=1 or w>.45*u or boundary:valid=False
        owned.update(matches);objects.append({'box':[xa+int(x),low,int(w),int(h)],'source_roles':matches,'touches_boundary':boundary})
    if owned!={r['id']for r in rows if r['value']['stem']is not None}:valid=False
    return {'accepted':valid,'objects':objects,'source_box':[xa,ya,xb,yb],'minimum_actual_vertical_extent_spaces':2.4,'reference_used':False}

def plan(image,primary,tokens,segmentation,beam_graph,candidate):
    from source_small_clef_context import templates as clef_cache
    from source_consensus_preserved_grace import templates as grace_cache
    from source_component_flags import glyphs as flag_cache
    from source_fast_flags import glyphs as original_flag_cache
    clef_cache.cache_clear();grace_cache.cache_clear();flag_cache.cache_clear();original_flag_cache.cache_clear()
    try:return _plan(image,primary,tokens,segmentation,beam_graph,candidate)
    finally:clef_cache.cache_clear();grace_cache.cache_clear();flag_cache.cache_clear();original_flag_cache.cache_clear()

def _plan(image,primary,tokens,segmentation,beam_graph,candidate):
    paths={k:Path(v).resolve()for k,v in dict(image=image,primary=primary,tokens=tokens,segmentation=segmentation,beam_graph=beam_graph).items()};candidate=Path(candidate).resolve();proposals=[];review=[]
    result=lambda:{'proposals':proposals,'review':review,'inference_inputs':{k:str(v)for k,v in paths.items()},'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in paths.values()],'candidate':str(candidate),'candidate_sha256':sha(candidate),'reference_used':False}
    g=cv2.imread(str(paths['image']),0);seg,prefix=extend(g,json.loads(paths['segmentation'].read_text()));u=json.loads(paths['beam_graph'].read_text())['unit'];tt=json.loads(paths['tokens'].read_text());root=ET.parse(paths['primary']).getroot();nowroot=ET.parse(candidate).getroot();base,reject=align(root,tt)
    if reject or len(root.findall('part'))!=1 or len(nowroot.findall('part'))!=1 or len(root.findall('part/measure'))!=len(nowroot.findall('part/measure')):return result()
    try:now=read(nowroot)
    except ValueError:return result()
    # Decoder flags only propose search windows. Every physical head/stem/
    # rail/rest in an entered window still needs independent source proof.
    counts=collections.Counter((n['measure'],n['staff'],n['step'],n['octave'])for n in base)
    search_points=[]
    for n in base:
        point=n['token'].get('image_coordinates')
        if point is None:continue
        # Every model grace remains a search proposal. A duplicate's two
        # attention points must be within four spaces because each must be
        # within two spaces of the same independently measured source head.
        if n['grace']:search_points.append(point)
        elif counts[n['measure'],n['staff'],n['step'],n['octave']]>1:
            peers=[q for q in base if q is not n and(q['measure'],q['staff'],q['step'],q['octave'])==(n['measure'],n['staff'],n['step'],n['octave'])and q['token'].get('image_coordinates')is not None]
            if any(abs(q['token']['image_coordinates'][0]-point[0])<4*u for q in peers):search_points.append(point)
    source=inventory(g,seg,tt,u,search_points);oldrests=rest_events(root);tagged=rest_events(replay(tt,[]));currentrests=rest_events(nowroot)
    for c in source['candidates']:
      lb,rb=c['barlines'];sis=c['staff_indices']
      for physical in sis:
        staff=str(sis.index(physical)+1);rows=copy.deepcopy([r for r in c['rows']if r['staff']==staff]);lookup={r['id']:r for r in rows}
        if not rows or any(r.get('two_actual_stem_roles')for r in rows)or any(r['staff_index']==physical for r in c.get('source_reduced_graces',[])):continue
        selectedids={f'h{i}'for r in rows for i in r['original_head_ids']}
        if any(q.get('head')in selectedids or q.get('head')is None for q in c['issues']):continue
        # Complete inventory failures on this staff may lack a timed row.
        unknown=[]
        for q in c['issues']:
            hid=q.get('head','')
            if hid.startswith('h')and hid[1:].isdigit():
                x,y=seg['heads'][int(hid[1:])]['center'];near=min(sis,key=lambda si:abs(np.mean([p[1]for p in seg['staffs'][si]['points'][0]['source_lines']])-y))
                if near==physical:unknown.append(q)
        if unknown:continue
        models=[]
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None or n['staff']!=staff or not lb['x']<point[0]<rb['x']:continue
            options=[j for j in range(len(seg['staffs']))if j%2==int(staff)-1];near=min(options,key=lambda j:abs(np.mean([p[1]for p in seg['staffs'][j]['points'][0]['source_lines']])-point[1]))
            if near==physical:models.append((i,n))
        measures={n['measure']for i,n in models}
        if len(measures)!=1:continue
        mi=next(iter(measures));current=[(i,n)for i,n in enumerate(now)if n['measure']==mi and n['staff']==staff]
        binding={};valid=True
        for voice in sorted({n['voice']for i,n in models}):
            aa=[(i,n)for i,n in models if n['voice']==voice];bb=[(i,n)for i,n in current if n['voice']==voice];sig=lambda n:(n['step'],n['alter'],n['octave'],n['grace'],n['node'].findtext('type'),len(n['node'].findall('dot')))
            if len(aa)!=len(bb)or[sig(n)for i,n in aa]!=[sig(n)for i,n in bb]:valid=False;break
            binding.update({i:j for(i,n),(j,q)in zip(aa,bb)})
        if not valid or len(binding)!=len(current):continue
        options={i:[r['id']for r in rows if(r['step'],r['octave'])==(n['step'],n['octave'])and abs(r['x']-n['token']['image_coordinates'][0])<2*u and abs(r['head']['center'][1]-n['token']['image_coordinates'][1])<6*u]for i,n in models}
        if any(len(hh)!=1 for hh in options.values()):continue
        byhead=collections.defaultdict(list)
        for i,hh in options.items():byhead[hh[0]].append(i)
        if set(byhead)!=set(lookup):continue
        duplicates=[]
        for hid,indices in byhead.items():
            r=lookup[hid];cost=lambda i:((base[i]['token']['image_coordinates'][0]-r['x'])/u)**2+.2*((base[i]['token']['image_coordinates'][1]-r['head']['center'][1])/u)**2
            ranked=sorted(indices,key=lambda i:(cost(i),i));winner=ranked[0]
            if len(ranked)>1:
                if len(ranked)!=2 or cost(ranked[1])-cost(winner)<.25 or any(not plain_duplicate(now[binding[i]]['node'])for i in ranked):valid=False;break
                if any(base[i]['grace']or base[i]['chord']for i in ranked)or len({(base[i]['step'],base[i]['alter'],base[i]['octave'],base[i]['node'].findtext('type'))for i in ranked})!=1:valid=False;break
                duplicates.append({'removed_ordinal':binding[ranked[1]],'retained_ordinal':binding[winner],'same_actual_single_stem_body':hid,'owner_costs':[cost(i)for i in ranked],'source_duplicate_role_absent':True})
            n=now[binding[winner]];r.update(ordinal=binding[winner],baseline_ordinal=winner,source_note={k:n[k]for k in FIELDS},source_token=base[winner]['token'],new_pitch=[n['step'],n['alter'],n['octave']])
            if n['node'].find('time-modification')is not None:valid=False;break
        if not valid or not duplicates and not any(r['source_note']['grace']for r in rows):continue
        vertical=complete_vertical_inventory(g,seg['staffs'][physical],c['barlines'],rows,u)
        if not vertical['accepted']:review.append({'measure':mi,'staff':staff,'reason':'unowned_actual_vertical_ink','inventory':vertical});continue
        clocks=source_streams(c,rows,staff,u)
        if len(clocks)!=1:review.append({'measure':mi,'staff':staff,'reason':'ordinary_staff_source_clock_not_unique','candidates':clocks});continue
        clock=clocks[0];length=F(clock['bar_length']);times=[t for m in nowroot.findall('part/measure')[:mi]for t in m.findall('attributes/time')]
        if not times or times[-1].find('senza-misura')is not None or not times[-1].findtext('beats','').isdigit()or F(int(times[-1].findtext('beats'))*4,int(times[-1].findtext('beat-type')))!=length:continue
        source_actualrests=[a['proof']for a in c['attacks']if a['rest']]
        restbinding=bind_rests(oldrests[mi],tagged[mi],currentrests[mi],source_actualrests,tt,u)
        if restbinding is None or restbinding['unmatched_model_rests']or any(r['current_rest_index']is None for r in restbinding['source_rests']):continue
        restby={tuple(r['proof']['box']):r for r in restbinding['source_rests']};usedvoices=set();streams=[]
        for attacks in clock['streams']:
            votes=collections.Counter(lookup[h]['source_note']['voice']for a in attacks for h in a['heads']);top=max(votes.values());voices=[v for v,n in votes.items()if n==top]
            if len(voices)!=1 or voices[0]in usedvoices:valid=False;break
            voice=voices[0];usedvoices.add(voice)
            for a in attacks:
                a['voice']=voice
                for hid in a['heads']:lookup[hid].update(onset=a['onset'],voice=voice)
                if a['rest']:
                    b=restby.get(tuple(a['proof']['proof']['box']))
                    if b is None or b['source_model_rest']['staff']!=staff or b['source_model_rest']['voice']!=voice:valid=False;break
                    a['binding']=b
            streams.append({'voice':voice,'staff':staff,'attacks':attacks})
        if not valid:continue
        signs=actual_signs(g,rows,u)
        for r in sorted(rows,key=lambda r:(F(r['onset']),r['x'])):
            old=r['source_note']
            if old['grace']:
                prior=[q for q in rows if(q['step'],q['octave'])==(r['step'],r['octave'])and F(q['onset'])<F(r['onset'])]
                if not prior or old['chord']or now[r['ordinal']]['node'].find('tie')is not None:valid=False;break
                peer=max(prior,key=lambda q:F(q['onset']));actual=[p for p in signs if p['classification']['kind']=='natural'and .2<(peer['x']-(p['box'][0]+p['box'][2]))/u<2.5 and abs(p['pitch_y']-peer['head']['center'][1])<.3*u]
                absent=exclude_sign(g,r['head'],seg['staffs'][physical],u,lb['x'],rows)
                if len(actual)!=1 or peer['source_note']['alter']!=0 or absent is None or not absent['accepted']:valid=False;break
                r['new_pitch']=[r['step'],0,r['octave']];r['ordinary_from_false_grace_proof']={'full_size_positive_body':r['shape_proof'],'complete_actual_rail_or_flag':r['value'],'prior_same_pitch_source_natural':actual[0],'prior_source_role':peer['id'],'all_supported_new_accidentals_excluded':absent,'latest_actual_same_pitch_attack_is_the_proved_natural':True}
            if any(r[k]!=old[k]for k in['voice','onset','duration'])or r['new_pitch']!=[old[k]for k in['step','alter','octave']]:
                n=now[r['ordinal']]['node']
                if n.find('tie')is not None or n.find('notations/tied')is not None:valid=False;break
        if not valid:continue
        rails=[b for b in c['source_rails']if set(b['source_role_ids'])<=set(lookup)];rr=[{**r,'ordinal':j}for j,r in enumerate(rows)];indices={r['id']:j for j,r in enumerate(rows)};groups=numeric_groups(g,rr,[{**b,'ordinals':[indices[h]for h in b['source_role_ids']]}for b in rails],u)
        for group in groups:group['supported_digit_exclusion']=exclude_digits(g,group['source_rail_group'],u,rows,signs,c['barlines'])
        if any(not q['supported_digit_exclusion']['excluded']or any(d['classification']['accepted']for d in q['digit_candidates'])for q in groups):review.append({'measure':mi,'staff':staff,'reason':'source_numeric_ambiguity','groups':groups});continue
        proposals.append({'measure':mi,'staff':staff,'physical_staff_index':physical,'unit':u,'bar_length':str(length),'source_rows':rows,'source_streams':streams,'source_rails':rails,'source_full_beam_groups':groups,'source_barlines':c['barlines'],'independent_vertical_source_inventory':vertical,'duplicate_model_nodes':duplicates,'source_clock_uniquely_derived_without_meter_target':clock,'complete_physical_staff_inventory':True,'other_staff_times_not_reinterpreted':True})
    return result()
