"""Source clock between complete independent accompaniment columns.

Supports a missing physical head inside a dense common rail, mixed beam
levels, source rests and actual chords. Ratios come from two source-proved
columns, never from the decoder clock, score-specific constants or references.
"""
import collections,copy,json,math,sys,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction as F
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
from source_chord_lobes import augment
from beam_graph import detect
from beam_groups import consolidate
from source_continuous_stacks import read as rails
from sloped_stacks import read as stack
from source_clock import head_ink
from ledger_pitch import read as ledger
from source_assignment import assign,head_spans
from score_mapping import align,read_notes
from repair_octave import written_index
from source_polyphonic_clock import read_value,WRITTEN
from source_backbone_values import stem
from source_cadenza import tokens_with_context,key_alter
from source_rest_values import read as read_rests
from octave_lines import staff_lines
from tuplet_digits import detect as digits
from glyph_reader import GlyphReader
from normalize_musicxml import normalize
from xml_events import analyze
from source_grace_slash import read as read_grace_slash

def dots(gray,head,u):
    x,y=head['center'];xa=round(x+.65*u);xb=round(x+2*u);ya=round(y-.8*u);yb=round(y+.6*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    patch=(gray[ya:yb,xa:xb]<130).astype('uint8');_,_,boxes,_=cv2.connectedComponentsWithStats(patch);found=[]
    for xx,yy,w,h,area in boxes[1:]:
        if xx==0 or yy==0 or xx+w>=patch.shape[1]or yy+h>=patch.shape[0]:continue
        if .18*u<w<.55*u and .18*u<h<.55*u and .65<w/h<1.5 and area/(w*h)>.6:found.append([int(xa+xx),int(ya+yy),int(w),int(h)])
    return found if len(found)<=1 else None

def inventory(image,primary,tokens,segmentation,beams,spans):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact baseline token provenance required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return None
    seg=augment(gray,segmentation,beams['unit']);fresh=consolidate(gray,detect(gray,seg));u=fresh['unit'];assigned,_=assign(notes,seg,spans,gray,2,{1:0},written_index)
    owned={a['head_id']:(i,notes[i],a)for i,a in assigned.items()if not a['assignment_ambiguous']and not a.get('reading_order_conflict')};groups=[]
    for beam in fresh['beams']:
        aa=sorted(beam['attacks'],key=lambda a:a['stem_x']);ids=[h for a in aa for h in a['head_ids']]
        if len(aa)<2 or len(ids)!=len(set(ids)):continue
        votes=collections.Counter((n['part'],n['measure'],n['staff'],n['voice'],a['staff_index'],n['clef'])for h in ids if h in owned for i,n,a in [owned[h]]if not n['grace'])
        if not votes or len(votes)!=1 or next(iter(votes.values()))<2:continue
        ctx=next(iter(votes));proof=rails(gray,beam,u)
        if proof is None:continue
        direction=aa[0]['heads'][0]['stem_direction']
        if any(h['stem_direction']!=direction for a in aa for h in a['heads']):continue
        middle=(aa[0]['stem_x']+aa[-1]['stem_x'])/2;outer=(min if direction=='up'else max)(proof['actual_rails'],key=lambda r:r['slope']*middle+r['intercept']);attacks=[];valid=True
        for attack in aa:
            sx=attack['stem_x'];sc=stack(gray,sx,outer['slope']*sx+outer['intercept'],outer['slope'],u);level=sc['count']
            if level not in [1,2,3,4]:valid=False;break
            hh=[]
            for hid in attack['head_ids']:
                h=seg['heads'][hid];geo=ledger(h,seg['staffs'][ctx[4]],ctx[5],gray);dd=dots(gray,h,u)
                if not head_ink(gray,{'head':h},u)['accepted']or geo is None or geo['residual']>.25 or dd is None or head_spans(h['center'],ctx[4],spans):valid=False;break
                entry=owned.get(hid);ni,n,_=entry if entry else(None,None,None)
                if n and(n['grace']or(n['part'],n['measure'],n['staff'],n['voice'])!=ctx[:4]or(n['step'],n['octave'])!=('CDEFGAB'[geo['index']%7],geo['index']//7)):valid=False;break
                hh.append({'head_id':hid,'note_ordinal':ni,'geometry':geo,'dot_boxes':dd,'pitch':None if n is None else[n['step'],n['alter'],n['octave']]})
            if not valid or len({len(h['dot_boxes'])for h in hh})!=1:valid=False;break
            typename={1:'eighth',2:'16th',3:'32nd',4:'64th'}[level]
            attacks.append({'x':float(np.mean([seg['heads'][h['head_id']]['center'][0]for h in hh])),'staff':ctx[2],'staff_index':ctx[4],'voice':ctx[3],'heads':hh,'type':typename,'dots':len(hh[0]['dot_boxes']),'written':str(WRITTEN[typename]*(F(3,2)if hh[0]['dot_boxes']else 1)),'beam_level':level,'stack':sc,'up':direction=='up','beam_id':beam['id'],'stem_x':sx,'ratio':None})
        if valid:groups.append({'beam_id':beam['id'],'context':ctx,'attacks':attacks,'proof':proof,'source_beam':beam})
    heads=lambda g:{h['head_id']for a in g['attacks']for h in a['heads']};groups=[g for g in groups if not any(g['context']==q['context']and heads(g)<heads(q)for q in groups)];unique={}
    for g in groups:unique.setdefault(tuple(sorted(heads(g))),g)
    return {'gray':gray,'root':root,'tokens':tt,'notes':notes,'assignments':assigned,'segmentation':seg,'beams':fresh,'groups':list(unique.values()),'unit':u}

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model):
    data=inventory(image,primary,tokens,segmentation,beams,spans)
    if data is None:return {'proposals':[],'review':[],'reference_used':False}
    gray=data['gray'];root=data['root'];tt=data['tokens'];notes=data['notes'];assigned=data['assignments'];seg=data['segmentation'];fresh=data['beams'];u=data['unit'];stats,_=analyze(primary);bymeasure=collections.defaultdict(list)
    for group in data['groups']:bymeasure[group['context'][:2]].append(group)
    proposals=[];review=[]
    for (pi,mi),groups in bymeasure.items():
        # This branch specifically addresses omitted physical heads in a
        # dense common beam. Other failures retain their existing owner.
        missing=[h for g in groups for a in g['attacks']for h in a['heads']if h['note_ordinal']is None]
        if not missing or not any(len(g['attacks'])>=4 and any(h['note_ordinal']is None for a in g['attacks']for h in a['heads'])for g in groups):continue
        nn=[(i,n)for i,n in enumerate(notes)if(n['part'],n['measure'])==(pi,mi)];m=root.findall('part')[pi-1].findall('measure')[mi-1]
        if any(len({n['voice']for i,n in nn if n['staff']==staff})!=1 for staff in ['1','2']):continue
        if len({g['context'][2]for g in groups})!=2:continue
        times=[t for t in stats['time_changes']if t['part']==pi and t['measure_index']<=mi and str(t['beats']).isdigit()and str(t['beat_type']).isdigit()]
        if not times:continue
        meter=F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));allheads=[h['head_id']for g in groups for a in g['attacks']for h in a['heads']]
        if len(allheads)!=len(set(allheads)):continue
        # Actual printed ratios have another source-proved path; do not
        # reinterpret a visible numeral through accompaniment compression.
        dd=digits(gray,{'beams':[g['source_beam']for g in groups],'unit':u})
        if any(d['classification'].get('accepted')for d in dd):continue
        attacks=[copy.deepcopy(a)for g in groups for a in g['attacks']];covered={h['note_ordinal']for a in attacks for h in a['heads']if h['note_ordinal']is not None};graces=[];valid=True
        for i,n in nn:
            if i in covered:continue
            a=assigned.get(i)
            if a is None or a['assignment_ambiguous']or a.get('reading_order_conflict'):valid=False;break
            h=a['head'];geo=ledger(h,seg['staffs'][a['staff_index']],n['clef'],gray)
            if geo is None or geo['residual']>.25 or('CDEFGAB'[geo['index']%7],geo['index']//7)!=(n['step'],n['octave'])or not head_ink(gray,{'head':h},u)['accepted']:valid=False;break
            if n['grace']:
                # Retain an already-small ornament, without using its
                # printed type or performance duration as a clock value.
                # A slash can intersect its flag; no failed flag classifier
                # is silently treated as measured rhythm evidence.
                up=stem(gray,h,u,True);down=stem(gray,h,u,False)
                if max(h['size'])>=.8*u or min(h['size'])>=.7*u or(up is None)==(down is None):valid=False;break
                slash=read_grace_slash(gray,h,up or down,u)
                graces.append({'note_ordinal':i,'head_id':a['head_id'],'x':h['center'][0],'staff':n['staff'],'voice':n['voice'],'small_head':h,'actual_stem':up or down,'actual_slash':slash,'original_notated_type_retained':n['node'].findtext('type'),'small_flag_type_independently_certified':False});covered.add(i);continue
            vp=read_value(gray,h,seg['staffs'][a['staff_index']],u)
            if vp is None or not vp.get('flag')or not vp['flag']['accepted']or vp['dots']:valid=False;break
            attacks.append({'x':h['center'][0],'staff':n['staff'],'staff_index':a['staff_index'],'voice':n['voice'],'heads':[{'head_id':a['head_id'],'note_ordinal':i,'pitch':[n['step'],n['alter'],n['octave']],'geometry':geo,'dot_boxes':[]}],'type':vp['type'],'dots':0,'written':str(WRITTEN[vp['type']]),'beam_level':0,'flag':vp['flag'],'up':vp['up'],'beam_id':None,'ratio':None});covered.add(i)
        if not valid or covered!={i for i,n in nn}:review.append({'measure':mi,'reason':'unproved_unbeamed_or_ornament_role'});continue
        # Every rest token must have an independently read real source glyph.
        rest_tokens=[];measure=1
        for ti,t in enumerate(tt[pi-1]):
            if 'barline'in t['rhythm']or 'repeat'in t['rhythm']:measure+=1
            elif measure==mi and t['rhythm'].startswith('rest')and t.get('image_coordinates'):rest_tokens.append((ti,t))
        found=[]
        for staff in ['1','2']:
            rr=[a for a in attacks if a['staff']==staff];sis={r['staff_index']for r in rr}
            if len(sis)!=1:valid=False;break
            si=next(iter(sis));token_x=[t['image_coordinates'][0]for ti,t in rest_tokens if('2'if t['position'].startswith('lower')else'1')==staff];xmin=min([r['x']for r in rr]+token_x)-2*u;xmax=max([r['x']for r in rr]+token_x)+2*u;ys=staff_lines(seg['staffs'][si],(xmin+xmax)/2)
            for rest in [r for r in read_rests(gray,[xmin,min(ys)-3*u,xmax,max(ys)+3*u],u)if r['accepted']]:
                x,y,w,h=rest['box'];cx=x+w/2;matching=[(ti,t)for ti,t in rest_tokens if('2'if t['position'].startswith('lower')else'1')==staff and abs(t['image_coordinates'][0]-cx)<1.5*u]
                if len(matching)!=1:valid=False;break
                ti,t=matching[0];voice={a['voice']for a in rr}
                if len(voice)!=1:valid=False;break
                found.append({'rest':True,'x':cx,'staff':staff,'staff_index':si,'voice':next(iter(voice)),'type':rest['kind'],'dots':0,'written':str(WRITTEN[rest['kind']]),'beam_level':0,'beam_id':None,'heads':[],'token_index':ti,'proof':rest,'ratio':None})
        if not valid or {r['token_index']for r in found}!={ti for ti,t in rest_tokens}or len(found)!=len(rest_tokens):review.append({'measure':mi,'reason':'unresolved_actual_rest_inventory'});continue
        attacks+=found;streams={staff:sorted([a for a in attacks if a['staff']==staff],key=lambda a:a['x'])for staff in ['1','2']};anchors=[];anchor_audit=[];scheduled=[]
        def add_anchor(x,time,basis):
            near={t for xx,t in anchors if abs(xx-x)<.4*u}
            if near and near!={time}:return False
            anchors.append((x,time));anchor_audit.append({'x':x,'time':str(time),'basis':basis});return True
        for staff,stream in streams.items():
            if sum((F(a['written'])for a in stream),F(0))!=meter:continue
            current=F(0)
            for a in stream:
                if not add_anchor(a['x'],current,'complete_independent_source_voice'):valid=False;break
                a.update(onset=str(current),duration=a['written']);scheduled.append(a);current+=F(a['written'])
        if not valid or not scheduled:continue
        compressed=[]
        for staff,stream in streams.items():
            if all(a in scheduled for a in stream):continue
            positions=[]
            for j,a in enumerate(stream):
                near={t for x,t in anchors if abs(x-a['x'])<.4*u}
                if len(near)>1:valid=False;break
                if near:positions.append((j,next(iter(near))))
            if not valid or not positions or positions[0]!=(0,F(0)):valid=False;break
            positions.append((len(stream),meter))
            for (start,ta),(end,tb)in zip(positions,positions[1:]):
                part=stream[start:end];written=sum((F(a['written'])for a in part),F(0));elapsed=tb-ta
                if elapsed<=0 or written<=0:valid=False;break
                scale=written/elapsed
                if scale!=1:
                    sounded=[a for a in part if not a.get('rest')];bids={a['beam_id']for a in sounded};level=min([a['beam_level']for a in sounded]or[0])
                    if not F(1)<scale<=F(2)or scale.numerator>16 or scale.denominator>16 or len(sounded)<3 or level<2 or len(bids)!=1 or None in bids:valid=False;break
                    beamid=next(iter(bids));group=next(g for g in groups if g['beam_id']==beamid);x1=part[0]['x'];x2=part[-1]['x']
                    if any(a.get('rest')and not x1<a['x']<x2 for a in part):valid=False;break
                    if any(a.get('rest')and WRITTEN[a['type']]>max(F(a0['written'])for a0 in sounded)for a in part):valid=False;break
                    compressed.append({'head_ids':[h['head_id']for a in part for h in a['heads']],'ratio':[scale.numerator,scale.denominator],'start':str(ta),'end':str(tb),'written_source_sum':str(written),'actual_beam':group['proof'],'rest_token_indices':[a['token_index']for a in part if a.get('rest')],'ratio_basis':'two_independent_source_columns; numeral not claimed printed'})
                current=ta
                for a in part:
                    a.update(onset=str(current),duration=str(F(a['written'])/scale),ratio=None if scale==1 else[scale.numerator,scale.denominator]);current+=F(a['duration']);scheduled.append(a)
                if current!=tb:valid=False;break
            if not valid:break
        if not valid or not compressed:review.append({'measure':mi,'reason':'unresolved_or_unproved_source_column_clock'});continue
        for a in scheduled:
            if any(abs(a['x']-b['x'])<.4*u and a['onset']!=b['onset']for b in scheduled if b is not a):valid=False;break
        if not valid:continue
        for grace in graces:
            following=[a for a in scheduled if a['staff']==grace['staff']and not a.get('rest')and .4*u<a['x']-grace['x']<3*u]
            if not following:valid=False;break
            target=min(following,key=lambda a:a['x']);grace.update(onset=target['onset'],duration='0',target_head_ids=[h['head_id']for h in target['heads']])
        if not valid:continue
        keys=[int(k.text)for bm in root.findall('part')[pi-1].findall('measure')[:mi]for k in bm.findall('attributes/key/fifths')];fifths=keys[-1]if keys else 0;recovered=[]
        for attack in scheduled:
            for h in attack['heads']:
                if h['note_ordinal']is not None:continue
                if attack.get('rest')or attack['beam_id']is None:valid=False;break
                group=next(g for g in groups if g['beam_id']==attack['beam_id']);same=[a for a in group['attacks']if a['x']<attack['x']-.4*u];later=[a for a in group['attacks']if a['x']>attack['x']+.4*u]
                if not same or not later or any(len(a['heads'])!=1 for a in same+later):valid=False;break
                previous=max(same,key=lambda a:a['x']);ph=seg['heads'][previous['heads'][0]['head_id']];shape=seg['heads'][h['head_id']];left=ph['center'][0]+ph['size'][0]/2+.1*u;glyph=GlyphReader(glyph_model).read(gray,[shape],u,{0:left})[0]
                if glyph['kind']!='none':valid=False;break
                idx=h['geometry']['index'];step='CDEFGAB'[idx%7];octave=idx//7;alter=key_alter(step,fifths)
                earlier=[n for i,n in nn if n['staff']==attack['staff']and(n['step'],n['octave'])==(step,octave)and n['token']['image_coordinates'][0]<attack['x']-.4*u]
                if any(n['alter']!=alter for n in earlier):valid=False;break
                h.update(pitch=[step,alter,octave],glyph=glyph,glyph_left_boundary=left);recovered.append(h)
            if not valid:break
        if not valid:review.append({'measure':mi,'reason':'omitted_head_pitch_or_accidental_unproved'});continue
        proposals.append({'part':pi,'measure':mi,'meter':str(meter),'attacks':sorted(scheduled,key=lambda a:(a['staff'],F(a['onset']),a['x'])),'graces':graces,'groups':groups,'compressed_groups':compressed,'recovered_heads':recovered,'anchors':anchor_audit,'baseline_signature':[{k:n[k]for k in ['staff','voice','step','alter','octave','onset','duration','grace','chord']}for i,n in nn],'baseline_ordinals':[i for i,n in nn],'reference_used':False,'decoder_clock_used_for_schedule':False,'printed_ratio_claimed':False})
    return {'proposals':proposals,'review':review,'primary':str(primary),'source':str(image),'reference_used':False,'local_segmentation':seg,'local_beams':fresh,'input_geometry_mutated':False}

def apply(plan,candidate,output):
    root=ET.parse(candidate).getroot();notes=read_notes(root);accepted=[];bindings={};not_applied=[]
    for p in plan['proposals']:
        nn=[n for n in notes if(n['part'],n['measure'])==(p['part'],p['measure'])];key=lambda d:json.dumps(d,sort_keys=True);bykey=collections.defaultdict(list)
        for n in nn:bykey[key({k:n[k]for k in p['baseline_signature'][0]})].append(n)
        expected=collections.Counter(key(s)for s in p['baseline_signature']);actual=collections.Counter({k:len(v)for k,v in bykey.items()});voices={s['voice']for s in p['baseline_signature']};seq=[{k:n[k]for k in p['baseline_signature'][0]}for n in nn]
        if expected!=actual or any([s for s in seq if s['voice']==v]!=[s for s in p['baseline_signature']if s['voice']==v]for v in voices):not_applied.append({'measure':p['measure'],'reason':'candidate_identity_or_within_voice_order_already_changed'});continue
        accepted.append(p);bindings[p['measure']]={i:bykey[key(s)].pop(0)['node']for i,s in zip(p['baseline_ordinals'],p['baseline_signature'])}
    if not accepted:Path(output).write_bytes(Path(candidate).read_bytes());return {'changes':[],'not_applied':not_applied,'reference_used':False}
    grid=math.lcm(*(int(x.text)for x in root.findall('part/measure/attributes/divisions')),*(F(a[k]).denominator for p in accepted for a in p['attacks']for k in ['onset','duration']));division=1
    for m in root.findall('part/measure'):
        for child in m:
            if child.tag=='attributes'and child.findtext('divisions'):division=int(child.findtext('divisions'))
            for x in child.iter():
                if x.tag in ['duration','offset']and x.text:
                    value=F(x.text)*grid/division;assert value.denominator==1;x.text=str(int(value))
                elif x.tag=='divisions':x.text=str(grid)
    changes=[]
    for p in accepted:
        m=root.findall('part')[p['part']-1].findall('measure')[p['measure']-1];original=bindings[p['measure']];streams=collections.defaultdict(list);beam_marks=collections.defaultdict(dict);tuplet_marks={}
        for compressed in p['compressed_groups']:
            sounded=[a for a in p['attacks']if any(h['head_id']in compressed['head_ids']for h in a['heads'])];sounded.sort(key=lambda a:F(a['onset']));tuplet_marks[sounded[0]['heads'][0]['head_id']]='start';tuplet_marks[sounded[-1]['heads'][0]['head_id']]='stop'
        for group in p['groups']:
            aa=sorted(group['attacks'],key=lambda a:a['x'])
            for level in range(1,max(a['beam_level']for a in aa)+1):
                runs=[]
                for j,a in enumerate(aa):
                    if a['beam_level']>=level:
                        if not runs or runs[-1][-1][0]!=j-1:runs.append([])
                        runs[-1].append((j,a))
                for run in runs:
                    for j,(_,a)in enumerate(run):
                        text=('backward hook'if a is aa[-1]else'forward hook')if len(run)==1 else'begin'if j==0 else'end'if j==len(run)-1 else'continue';beam_marks[a['heads'][0]['head_id']].setdefault(level,text)
        for a in p['attacks']:
            if a.get('rest'):
                node=ET.Element('note');ET.SubElement(node,'rest');ET.SubElement(node,'duration').text=str(int(F(a['duration'])*grid));ET.SubElement(node,'voice').text=a['voice'];ET.SubElement(node,'type').text=a['type'];ET.SubElement(node,'staff').text=a['staff'];nodes=[node]
            else:
                nodes=[]
                for j,h in enumerate(a['heads']):
                    if h['note_ordinal']is None:
                        node=ET.Element('note');pitch=ET.SubElement(node,'pitch')
                        for tag,v in zip(['step','alter','octave'],h['pitch']):ET.SubElement(pitch,tag).text=str(v)
                        ET.SubElement(node,'staff').text=a['staff']
                    else:node=copy.deepcopy(original[h['note_ordinal']])
                    for tag in ['chord','grace','duration','voice','type','dot','time-modification','beam','stem']:
                        for x in node.findall(tag):node.remove(x)
                    for ns in node.findall('notations'):
                        for x in ns.findall('tuplet'):ns.remove(x)
                    if j:ET.SubElement(node,'chord')
                    ET.SubElement(node,'duration').text=str(int(F(a['duration'])*grid));ET.SubElement(node,'voice').text=a['voice'];ET.SubElement(node,'type').text=a['type'];ET.SubElement(node,'stem').text='up'if a['up']else'down'
                    for k in range(a['dots']):ET.SubElement(node,'dot')
                    if j==0:
                        for level,text in sorted(beam_marks[h['head_id']].items()):ET.SubElement(node,'beam',number=str(level)).text=text
                    nodes.append(node)
            if a['ratio']:
                for node in nodes:
                    tm=ET.SubElement(node,'time-modification');ET.SubElement(tm,'actual-notes').text=str(a['ratio'][0]);ET.SubElement(tm,'normal-notes').text=str(a['ratio'][1]);ET.SubElement(tm,'normal-type').text=a['type']
                if a['heads']and a['heads'][0]['head_id']in tuplet_marks:
                    node=nodes[0];ns=node.find('notations')
                    if ns is None:ns=ET.SubElement(node,'notations')
                    ET.SubElement(ns,'tuplet',{'number':'1','type':tuplet_marks[a['heads'][0]['head_id']],'bracket':'no','show-number':'none'})
            streams[a['voice']].append((F(a['onset']),a['x'],F(a['duration']),nodes))
        for grace in p['graces']:
            node=copy.deepcopy(original[grace['note_ordinal']])
            if grace.get('actual_slash'):node.find('grace').set('slash','yes')
            streams[grace['voice']].append((F(grace['onset']),grace['x'],F(0),[node]))
        prefix=[c for c in m if c.tag not in ['note','backup','forward','barline']];tail=[c for c in m if c.tag=='barline'];children=prefix;current=F(0)
        for voice,rr in sorted(streams.items()):
            if current:
                backup=ET.Element('backup');ET.SubElement(backup,'duration').text=str(int(current*grid));children.append(backup)
            current=F(0)
            for onset,x,duration,nodes in sorted(rr,key=lambda a:(a[0],a[1])):
                assert onset==current,'Source role must fill the bar without manufactured rests';children+=nodes;current+=duration
        children+=tail;m[:]=children;changes.append({'measure':p['measure'],'recovered_head_ids':[h['head_id']for h in p['recovered_heads']],'recovered_pitches':[h['pitch']for h in p['recovered_heads']],'inferred_ratios':[g['ratio']for g in p['compressed_groups']],'ratio_not_claimed_printed':True,'actual_chord_head_counts':[len(a['heads'])for a in p['attacks']if len(a['heads'])>1]})
    raw=Path(output).with_suffix('.source-raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,output);raw.unlink();return {'changes':changes,'not_applied':not_applied,'reference_used':False}
