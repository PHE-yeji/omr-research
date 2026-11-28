"""Source-proved complete two-staff clock; printed counts need column evidence.

Experimental optional pass. No reference, score name, known measure, or expected note count
enters recognition. Supports one monophonic role per staff, without rests.
"""
import collections,copy,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
import cv2
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from source_clock import head_ink
from source_polyphonic_clock import read_value,WRITTEN
from source_continuous_stacks import read as rails
from source_chord_lobes import augment
from beam_graph import detect as graph
from beam_groups import consolidate
from tuplet_digits import detect as digits
from xml_events import analyze
from octave_lines import staff_lines

def plan(image,primary,tokens,segmentation,beams,spans):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();notes,reject=align(root,json.loads(Path(tokens).read_text()))
    if reject:raise ValueError('Exact baseline token replay required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[],'reference_used':False}
    u=beams['unit'];seg=augment(gray,segmentation,u);fresh=consolidate(gray,graph(gray,seg));assigned,_=assign(notes,seg,spans,gray,2,{1:0},written_index)
    owner=collections.defaultdict(list)
    for i,a in assigned.items():
        if not a['assignment_ambiguous']and not a.get('reading_order_conflict'):owner[a['head_id']].append(i)
    groups=[]
    for bb in fresh['beams']:
        attacks=sorted(bb['attacks'],key=lambda a:a['stem_x']);ids=[h for a in attacks for h in a['head_ids']]
        if len(attacks)<2 or any(len(a['head_ids'])!=1 for a in attacks)or len(ids)!=len(set(ids)):continue
        if any(len(owner[h])!=1 for h in ids):continue
        indices=[owner[h][0]for h in ids];ctx={(notes[i]['part'],notes[i]['measure'],notes[i]['staff'],notes[i]['voice'])for i in indices}
        if len(ctx)!=1:continue
        proof=rails(gray,bb,u)
        if proof is None or proof['count']not in [1,2,3,4]:continue
        if any(not head_ink(gray,{'head':seg['heads'][h]},u)['accepted']for h in ids):continue
        mid=(bb['x_start']+bb['x_end'])/2;directions={h['stem_direction']for a in attacks for h in a['heads']}
        if len(directions)!=1:continue
        outer=(min if next(iter(directions))=='up'else max)(proof['actual_rails'],key=lambda r:r['slope']*mid+r['intercept'])
        b=copy.deepcopy(bb);b.update(slope=outer['slope'],intercept=outer['intercept']);dd=digits(gray,{'beams':[b],'unit':u})
        groups.append({'context':list(next(iter(ctx))),'ordinals':indices,'head_ids':ids,'beam_level':proof['count'],'proof':proof,'beam':b,'digit_candidates':dd})
    groups=[g for g in groups if not any(g['context']==q['context']and set(g['head_ids'])<set(q['head_ids'])for q in groups)]
    groups=list({tuple(g['head_ids']):g for g in groups}.values());stats,_=analyze(primary);proposals=[];review=[]
    for mi,m in enumerate(root.findall('part/measure'),1):
        nn=[(i,n)for i,n in enumerate(notes)if n['measure']==mi];gg=[g for g in groups if g['context'][1]==mi]
        if not gg or not any(d['classification'].get('accepted')for g in gg for d in g['digit_candidates']):continue
        if any(n['grace']or n['chord']for i,n in nn)or m.findall('note/rest')or any(len({n['voice']for i,n in nn if n['staff']==staff})!=1 for staff in ['1','2']):continue
        ids=[i for g in gg for i in g['ordinals']]
        if len(ids)!=len(set(ids)):continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and str(t['beats']).isdigit()and str(t['beat_type']).isdigit()]
        if not times:continue
        meter=F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));units=[];valid=True
        for g in gg:
            dd=[d for d in g['digit_candidates']if d['classification'].get('accepted')]
            if len(dd)>1 or dd and dd[0]['classification']['value']!=len(g['ordinals']):valid=False;break
            rows=[]
            for i in g['ordinals']:
                n=notes[i];a=assigned[i];vp=read_value(gray,a['head'],seg['staffs'][a['staff_index']],u)
                if vp is None or vp['dots']or not .8*u<max(a['head']['size'])<2*u:valid=False;break
                # A complete physical rail can establish a last-note beam
                # even when the local stem sampler looks beyond its end.
                rows.append({'ordinal':i,'x':a['head']['center'][0],'proof':vp})
            if not valid:break
            units.append({'staff':g['context'][2],'voice':g['context'][3],'rows':rows,'written':str(F(1,2**g['beam_level'])),'type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[g['beam_level']],'dots':0,'digit':dd[0]if dd else None,'ratio':None,'beam_proof':g['proof']})
        if not valid:continue
        # A clearly readable additional physical role within the covered
        # source span vetoes rescheduling an incomplete candidate. Ambiguous
        # fragments are recorded, never claimed to certify full inventory.
        orphan_roles=[];ambiguous_fragments=[]
        used={assigned[i]['head_id']for i,n in nn if i in assigned}
        for staff in ['1','2']:
            rr=[assigned[i]for i,n in nn if n['staff']==staff and i in assigned]
            if not rr:continue
            si=rr[0]['staff_index'];xa=min(a['head']['center'][0]for a in rr)-.5*u;xb=max(a['head']['center'][0]for a in rr)+.5*u
            for hi,head in enumerate(seg['heads']):
                x,y=head['center']
                if hi in used or not xa<x<xb:continue
                nearest=min(range(len(seg['staffs'])),key=lambda k:abs(sum(staff_lines(seg['staffs'][k],x))/5-y))
                if nearest!=si or abs(sum(staff_lines(seg['staffs'][si],x))/5-y)>10*u:continue
                vp=read_value(gray,head,seg['staffs'][si],u)
                if vp is not None:orphan_roles.append({'head_id':hi,'center':head['center'],'value':vp})
                else:ambiguous_fragments.append({'head_id':hi,'center':head['center']})
        if orphan_roles:review.append({'measure':mi,'reason':'additional_unrecognized_source_role','roles':orphan_roles});continue
        for i,n in nn:
            if i in ids:continue
            a=assigned.get(i)
            if a is None or a['assignment_ambiguous']or a.get('reading_order_conflict'):valid=False;break
            vp=read_value(gray,a['head'],seg['staffs'][a['staff_index']],u)
            if vp is None or vp['beam_level']!=0 and not vp.get('flag')or max(a['head']['size'])<.8*u:valid=False;break
            written=WRITTEN[vp['type']]*(F(3,2)if vp['dots']else 1)
            units.append({'staff':n['staff'],'voice':n['voice'],'rows':[{'ordinal':i,'x':a['head']['center'][0],'proof':vp}],'written':str(written),'type':vp['type'],'dots':vp['dots'],'digit':None,'ratio':None})
        if not valid:continue
        streams={staff:sorted([v for v in units if v['staff']==staff],key=lambda v:v['rows'][0]['x'])for staff in ['1','2']};anchors=[];done=[]
        for staff,stream in streams.items():
            if any(v['digit']for v in stream)or sum((F(v['written'])*len(v['rows'])for v in stream),F(0))!=meter:continue
            cursor=F(0)
            for unit in stream:
                d=F(unit['written']);unit.update(start=str(cursor),duration=str(d))
                anchors.extend((r['x'],cursor+j*d)for j,r in enumerate(unit['rows']));done.append(unit);cursor+=len(unit['rows'])*d
        if not anchors:review.append({'measure':mi,'reason':'no_complete_independent_source_backbone'});continue
        for staff,stream in streams.items():
            if all(v in done for v in stream):continue
            cursor=F(0)
            for j,unit in enumerate(stream):
                start={t for x,t in anchors if abs(x-unit['rows'][0]['x'])<.4*u}
                if start!={cursor}:valid=False;break
                if unit['digit']:
                    end={meter}if j==len(stream)-1 else{t for x,t in anchors if abs(x-stream[j+1]['rows'][0]['x'])<.4*u}
                    if len(end)!=1:valid=False;break
                    end=next(iter(end));count=unit['digit']['classification']['value'];d=(end-cursor)/count;normal=(end-cursor)/F(unit['written'])
                    if d<=0 or normal.denominator!=1 or not 1<=normal<=16 or normal==count or not F(1,2)<=F(count)/normal<=2:valid=False;break
                    unit['ratio']=[count,int(normal)];unit['source_columns']={'start':str(cursor),'end':str(end),'start_x':unit['rows'][0]['x'],'end_x':None if j==len(stream)-1 else stream[j+1]['rows'][0]['x'],'end_is_complete_source_bar':j==len(stream)-1}
                else:d=F(unit['written'])
                unit.update(start=str(cursor),duration=str(d));done.append(unit);cursor+=len(unit['rows'])*d
            if not valid or cursor!=meter:valid=False;break
        if not valid:review.append({'measure':mi,'reason':'source_columns_or_complete_clock_conflict'});continue
        if set(i for v in done for i in [r['ordinal']for r in v['rows']])!={i for i,n in nn}:continue
        # Polyrhythmic groups can have no shared interior attack. Their two
        # boundaries, together with a complete independent physical stream,
        # prove the interval; never invent simultaneous interior attacks.
        # All ordinary roles also had to agree with the opposite stream.
        proposals.append({'part':1,'measure':mi,'meter':str(meter),'units':done,'baseline':[{k:n[k]for k in ['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave']}for i,n in nn],'unproved_fragments':ambiguous_fragments,'complete_source_note_inventory_certified':False,'reference_used':False,'decoder_clock_used_for_source_schedule':False})
    return {'proposals':proposals,'review':review,'primary':str(primary),'reference_used':False}

def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();original=read_notes(ET.parse(p['primary']).getroot());current=read_notes(root);changes=[];withheld=[];already_correct=[]
    for pr in p['proposals']:
        actual=[n for n in current if n['measure']==pr['measure']and n['part']==pr['part']];baseline=pr['baseline'];bindings={};valid=len(actual)==len(baseline)
        for unit in pr['units']:
            for row in unit['rows']:
                old=original[row['ordinal']];j=unit['rows'].index(row);target_onset=F(unit['start'])+j*F(unit['duration'])
                matches=[n for n in actual if all(n[k]==old[k]for k in ['part','measure','staff','voice','grace','chord','step','alter'])and (n['onset'],n['duration'])in [(old['onset'],old['duration']),(str(target_onset),unit['duration'])]and n['octave']in [old['octave'],old['octave']+1,old['octave']-1]]
                if len(matches)!=1:valid=False;break
                bindings[row['ordinal']]=matches[0]
        if not valid or len({id(n['node'])for n in bindings.values()})!=len(baseline):withheld.append({'measure':pr['measure'],'reason':'current_note_identity_conflict'});continue
        # Uniform full rails cannot override independently read extra beams.
        # Only a final bare-stem sample beyond a proved rail endpoint may
        # have read quarter; its actual stem must match the source contact.
        for unit in pr['units']:
            if not unit.get('beam_proof'):continue
            for j,row in enumerate(unit['rows']):
                vp=row['proof'];contacts=unit['beam_proof']['actual_contacts']
                endpoint_quarter=j==len(unit['rows'])-1 and vp['type']=='quarter'and vp['beam_level']==0
                if vp['type']!=unit['type']and not endpoint_quarter:valid=False;break
                if not any(abs(c['stem_x']-vp['stem']['x'])<.3*unit['beam_proof']['actual_rails'][0]['unit']for c in contacts):valid=False;break
        if not valid:withheld.append({'measure':pr['measure'],'reason':'source_local_value_or_stem_conflict'});continue
        equal=True
        for unit in pr['units']:
            for j,row in enumerate(unit['rows']):
                n=bindings[row['ordinal']];node=n['node'];ratio=unit['ratio']
                equal &= F(n['onset'])==F(unit['start'])+j*F(unit['duration'])and n['duration']==unit['duration']and node.findtext('type')==unit['type']and len(node.findall('dot'))==unit['dots']and node.findtext('time-modification/actual-notes')==(str(ratio[0])if ratio else None)and node.findtext('time-modification/normal-notes')==(str(ratio[1])if ratio else None)
        if equal:already_correct.append(pr['measure']);continue
        part=root.findall('part')[pr['part']-1];m=part.findall('measure')[pr['measure']-1];div=1
        for mm in part.findall('measure')[:pr['measure']]:
            if mm.findtext('attributes/divisions'):div=int(mm.findtext('attributes/divisions'))
        # Source octave directions follow the same physical note boundary,
        # rather than the obsolete decoder time. Other direction semantics
        # require a separate proof and withhold this narrow transaction.
        cursor=F(0);placements=[]
        for child in m:
            if child.tag in ['backup','forward']:cursor+=F(int(child.findtext('duration')),div)*(1 if child.tag=='forward'else-1)
            elif child.tag=='note':
                if child.find('chord')is None and child.find('grace')is None:cursor+=F(int(child.findtext('duration','0')),div)
            elif child.tag not in ['attributes','print','barline']:placements.append((child,cursor))
        newtime={r['ordinal']:(F(v['start'])+j*F(v['duration']),F(v['duration']))for v in pr['units']for j,r in enumerate(v['rows'])};placement_times=[]
        for child,time in placements:
            shift=child.find('direction-type/octave-shift')
            if child.tag!='direction'or shift is None or child.find('offset')is not None or any(e.tag not in ['direction-type','staff']for e in child):valid=False;break
            staff=child.findtext('staff','1');stop=shift.get('type')=='stop'
            candidates=[i for i,n in bindings.items()if n['staff']==staff and (F(n['onset'])+F(n['duration'])if stop else F(n['onset']))==time]
            if len(candidates)!=1:valid=False;break
            onset,duration=newtime[candidates[0]];placement_times.append((child,onset+duration if stop else onset))
        if not valid:withheld.append({'measure':pr['measure'],'reason':'unsupported_or_unbound_context_node'});continue
        grid=math.lcm(div,*(F(v[k]).denominator for v in pr['units']for k in ['start','duration']))
        # Only this measure receives a new division grid; next measure gets
        # its original inherited grid explicitly to avoid altering any events.
        attrs=m.find('attributes')
        if attrs is None:attrs=ET.Element('attributes');m.insert(0,attrs)
        dn=attrs.find('divisions')
        if dn is None:dn=ET.Element('divisions');attrs.insert(0,dn)
        dn.text=str(grid)
        nextms=part.findall('measure')[pr['measure']:pr['measure']+1]
        if nextms and nextms[0].findtext('attributes/divisions')is None:
            na=nextms[0].find('attributes')
            if na is None:na=ET.Element('attributes');nextms[0].insert(0,na)
            nd=ET.Element('divisions');nd.text=str(div);na.insert(0,nd)
        children=[c for c in m if c.tag in ['attributes','print']];tail=m.findall('barline')
        # Directions are reinserted at the proved source note boundary below.
        pending=list(placement_times)
        for si,staff in enumerate(['1','2']):
            if si:bk=ET.Element('backup');ET.SubElement(bk,'duration').text=str(int(F(pr['meter'])*grid));children.append(bk)
            for unit in sorted([v for v in pr['units']if v['staff']==staff],key=lambda v:F(v['start'])):
                for j,row in enumerate(unit['rows']):
                    start=F(unit['start'])+j*F(unit['duration'])
                    for direction,time in list(pending):
                        if direction.findtext('staff','1')==staff and time==start:children.append(copy.deepcopy(direction));pending.remove((direction,time))
                    node=copy.deepcopy(bindings[row['ordinal']]['node']);node.find('duration').text=str(int(F(unit['duration'])*grid));node.find('type').text=unit['type']
                    for tag in ['dot','time-modification','beam','stem']:
                        for e in node.findall(tag):node.remove(e)
                    type_index=list(node).index(node.find('type'))
                    for k in range(unit['dots']):node.insert(type_index+1+k,ET.Element('dot'))
                    for ns in node.findall('notations'):
                        for e in ns.findall('tuplet'):ns.remove(e)
                    if unit['ratio']:
                        tm=ET.Element('time-modification');ET.SubElement(tm,'actual-notes').text=str(unit['ratio'][0]);ET.SubElement(tm,'normal-notes').text=str(unit['ratio'][1]);ET.SubElement(tm,'normal-type').text=unit['type']
                        insert=next((i for i,e in enumerate(node)if e.tag in ['stem','notehead','staff','beam','notations','lyric']),len(node));node.insert(insert,tm)
                        if j in [0,len(unit['rows'])-1]:
                            ns=node.find('notations')
                            if ns is None:ns=ET.SubElement(node,'notations')
                            ET.SubElement(ns,'tuplet',{'type':'start'if j==0 else'stop','number':'1','bracket':'no','show-number':'actual'})
                    stem=ET.Element('stem');stem.text='up'if row['proof']['up']else'down'
                    insert=next((k for k,e in enumerate(node)if e.tag in ['notehead','staff','notations','lyric']),len(node));node.insert(insert,stem)
                    if unit.get('beam_proof'):
                        count=unit['beam_proof']['count']
                        for level in range(1,count+1):
                            beam=ET.Element('beam',{'number':str(level)});beam.text='begin'if j==0 else'end'if j==len(unit['rows'])-1 else'continue'
                            insert=next((k for k,e in enumerate(node)if e.tag in ['notations','lyric']),len(node));node.insert(insert,beam)
                    children.append(node)
            for direction,time in list(pending):
                if direction.findtext('staff','1')==staff and time==F(pr['meter']):children.append(copy.deepcopy(direction));pending.remove((direction,time))
        assert not pending,'Source direction attachment was not serialized'
        children+=tail;m[:]=children;changes.append({'measure':pr['measure'],'notes':len(bindings),'ratios':[v['ratio']for v in pr['units']if v['ratio']]})
    if not changes:Path(output).write_bytes(Path(candidate).read_bytes())
    else:ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True)
    return {'changes':changes,'withheld':withheld,'already_correct_measures':already_correct,'reference_used':False}
