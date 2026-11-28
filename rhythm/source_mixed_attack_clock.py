"""Source clock for complete measured two-hand streams, including chord tuplets.

Beam attacks own all chord heads simultaneously. Ordinary values and explicit
source digits establish a whole backbone; other groups need two independent
time columns. No score names, note inventory or reference timings enter plan.
"""
import collections,copy,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from ledger_pitch import read as ledger
from source_clock import head_ink
from source_continuous_stacks import read as rails
from sloped_stacks import read as stack
from tuplet_digits import detect as digits
from glyph_reader import GlyphReader
from normalize_musicxml import normalize
from xml_events import analyze
from source_beam_identity_pitch import plan as pitch_plan
from source_flag_values import read as flag

def monotone_partial(positions,points,tolerance,equivalent=False):
    """Unique best increasing matching; unmatched physical attacks survive."""
    import itertools
    if len(points)>len(positions):return None
    trials=[]
    for selected in itertools.combinations(range(len(positions)),len(points)):
        dx=[abs(positions[j]-x)/tolerance for j,x in zip(selected,points)]
        if any(d>1 for d in dx):continue
        trials.append((sum(d*d for d in dx),selected))
    trials.sort()
    if not trials:return None
    if len(trials)>1 and trials[1][0]-trials[0][0]<.2:
        if not equivalent:return None
        # Identity is exchangeable only for equal repeated source pitches
        # and roles with no expressive notation. Clock outputs are identical.
        return min(t[1]for t in trials if t[0]-trials[0][0]<.2)
    return trials[0][1]

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact baseline source identity required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[{'reason':'requires_one_grand_staff_part'}],'reference_used':False}
    assignments,_=assign(notes,segmentation,spans,gray,2,{1:0},written_index);owned={a['head_id']:(i,notes[i],a)for i,a in assignments.items()if not a['assignment_ambiguous']and not a.get('reading_order_conflict')};u=beams['unit'];pp=pitch_plan(image,primary,tokens,segmentation,beams,spans,glyph_model);override={};pitch_edits={}
    for p in pp['proposals']:
        pitch_edits[p['note_ordinal']]=p
        for row in p['actual_group_identity']:override[row['head_id']]=row['note_ordinal']
    for h,i in override.items():
        geo_context=next(a for ni,a in assignments.items()if notes[ni]['part']==notes[i]['part']and notes[ni]['measure']==notes[i]['measure']and notes[ni]['staff']==notes[i]['staff'])
        owned[h]=(i,notes[i],{'staff_index':geo_context['staff_index'],'head_id':h,'head':segmentation['heads'][h]})
    stats,_=analyze(primary);beam_sources=[];review=[]
    for b in beams['beams']:
        aa=sorted(b['attacks'],key=lambda a:a['stem_x'])
        if len(aa)<2:continue
        ids=[h for a in aa for h in a['head_ids']]
        if len(ids)!=len(set(ids)):continue
        anchors=[owned[h]for h in ids if h in owned];votes=collections.Counter((n['part'],n['measure'],n['staff'],n['voice'],a['staff_index'],n['clef'])for i,n,a in anchors)
        if not votes:continue
        ctx,count=votes.most_common(1)[0]
        if count<2 or any(k!=ctx for k in votes):continue
        proof=rails(gray,b,u)
        if proof is None:continue
        rr=proof['actual_rails'];slope=rr[0]['slope'];middle=(aa[0]['stem_x']+aa[-1]['stem_x'])/2;intercept=float(np.median([r['slope']*middle+r['intercept']for r in rr]))-slope*middle;attacks=[];valid=True
        for attack in aa:
            sc=stack(gray,attack['stem_x'],slope*attack['stem_x']+intercept,slope,u);level=sc['count']
            if level not in[1,2,3,4]:valid=False;break
            hh=[]
            for hi in attack['head_ids']:
                h=segmentation['heads'][hi];geo=ledger(h,segmentation['staffs'][ctx[4]],ctx[5],gray)
                if not head_ink(gray,{'head':h},u)['accepted']or geo is None or geo['residual']>.25:valid=False;break
                ni,n,a=owned[hi]if hi in owned else(None,None,None)
                hh.append({'head_id':hi,'note_ordinal':ni,'raw_step':'CDEFGAB'[geo['index']%7],'raw_octave':geo['index']//7,'geometry':geo})
            if not valid:break
            attacks.append({'x':float(np.mean([segmentation['heads'][h['head_id']]['center'][0]for h in hh])),'stem_x':attack['stem_x'],'heads':hh,'level':level,'stack':sc,'stem_direction':attack['heads'][0]['stem_direction']})
        if valid:beam_sources.append({'beam_id':b['id'],'context':ctx,'attacks':attacks,'proof':proof})
    # Remove true subset Hough hypotheses and exact duplicate contacts.
    def heads(g):return {h['head_id']for a in g['attacks']for h in a['heads']}
    beam_sources=[g for g in beam_sources if not any(g['context']==q['context']and heads(g)<heads(q)for q in beam_sources)]
    unique={}
    for g in beam_sources:
        key=tuple(sorted(heads(g)))
        if key not in unique:unique[key]=g
    beam_sources=list(unique.values());bymeasure=collections.defaultdict(list)
    for g in beam_sources:bymeasure[g['context'][:2]].append(g)
    proposals=[]
    for (pi,mi),gg in bymeasure.items():
        nn=[(i,n)for i,n in enumerate(notes)if(n['part'],n['measure'])==(pi,mi)];m=root.findall('part')[pi-1].findall('measure')[mi-1]
        if any(n.find('rest')is not None for n in m.findall('note'))or any(n['grace']for i,n in nn):continue
        if len({n['voice']for i,n in nn if n['staff']=='1'})!=1 or len({n['voice']for i,n in nn if n['staff']=='2'})!=1:continue
        if {g['context'][2]for g in gg}!={'1','2'}:continue
        allheads=[h for g in gg for h in heads(g)]
        if len(allheads)!=len(set(allheads)):continue
        times=[t for t in stats['time_changes']if t['part']==pi and t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        t=times[-1]
        if not str(t['beats']).isdigit()or not str(t['beat_type']).isdigit():continue
        meter=F(int(t['beats'])*4,int(t['beat_type']));units=[];covered=set();valid=True
        # Actual uniform source subgroups determine where a numeral belongs.
        subgroup_beams=[]
        for g in gg:
            runs=[]
            for attack in g['attacks']:
                if not runs or attack['level']!=runs[-1][-1]['level']:runs.append([])
                runs[-1].append(attack)
            for aa in runs:
                # Decoder notes can be ambiguous between repeated identical
                # chords. Match entire attacks in source order, then chord
                # members by the independently read lattice. Missing attacks
                # stay unbound and are recovered only after glyph checks.
                missing=any(h['note_ordinal']is None for a in aa for h in a['heads'])
                if missing and any(len(a['heads'])>1 for a in aa):
                    ctx=g['context'];available={i for a in aa for h in a['heads']for i in[h['note_ordinal']]if i is not None}
                    candidates=[]
                    for i,n in nn:
                        point=n['token'].get('image_coordinates')
                        if (n['staff'],n['voice'])!=ctx[2:4]or point is None or not aa[0]['x']-u<point[0]<aa[-1]['x']+u:continue
                        old=assignments.get(i)
                        if old and not old['assignment_ambiguous']and not old.get('reading_order_conflict')and old['head_id']not in{h['head_id']for a in aa for h in a['heads']}:continue
                        candidates.append((i,n))
                    chords=[]
                    for i,n in sorted(candidates,key=lambda row:row[1]['token']['token_index']):
                        # Generator chord order may be reversed. Shared
                        # baseline onset identifies this source attack only;
                        # its numeric timing is never used by the clock.
                        existing=next((c for c in chords if c[0][1]['onset']==n['onset']),None)
                        if existing is None:chords.append([(i,n)])
                        else:existing.append((i,n))
                    chords.sort(key=lambda c:min(n['token']['token_index']for i,n in c));xx=[float(np.median([n['token']['image_coordinates'][0]for i,n in c]))for c in chords]
                    lattice=[sorted((h['raw_step'],h['raw_octave'])for h in a['heads'])for a in aa]
                    # First anchored chord keeps its expressive start. Only
                    # later unadorned repeated roles may exchange identity.
                    plain=all(not n['node'].findall('tie')and not n['node'].findall('accidental')and
                              all(e.tag=='tuplet'for ns in n['node'].findall('notations')for e in ns)
                              for chord in chords[1:]for i,n in chord)
                    binding=monotone_partial([a['x']for a in aa],xx,1.8*u,equivalent=all(v==lattice[0]for v in lattice)and plain)
                    if binding is None:valid=False;break
                    for a in aa:
                        for h in a['heads']:h['note_ordinal']=None
                    for j,chord in zip(binding,chords):
                        attack=aa[j];used=set()
                        for i,n in chord:
                            options=[h for h in attack['heads']if h['head_id']not in used and(h['raw_step'],h['raw_octave'])==(n['step'],n['octave'])]
                            if len(options)!=1:valid=False;break
                            options[0]['note_ordinal']=i;used.add(options[0]['head_id'])
                        if not valid:break
                    if not valid:break
                data={'context':g['context'],'attacks':aa,'beam_id':g['beam_id'],'proof':g['proof'],'written':str(F(1,2**aa[0]['level'])),'ratio':None,'fixed':len(aa)<3}
                if len(aa)>=3:
                    b=copy.deepcopy(beams['beams'][g['beam_id']]);b['attacks']=[a for a in b['attacks']if any(abs(a['stem_x']-r['stem_x'])<.1*u for r in aa)];pr=rails(gray,b,u)
                    if pr is None or pr['count']!=aa[0]['level']:valid=False;break
                    middle=(aa[0]['stem_x']+aa[-1]['stem_x'])/2
                    outer=max if aa[0]['stem_direction']=='down'else min
                    rail=outer(pr['actual_rails'],key=lambda r:r['slope']*middle+r['intercept'])
                    b.update(slope=rail['slope'],intercept=rail['intercept'],x_start=aa[0]['stem_x'],x_end=aa[-1]['stem_x'],id=len(subgroup_beams));subgroup_beams.append((b,data))
                units.append(data)
                covered|={h['note_ordinal']for a in aa for h in a['heads']if h['note_ordinal']is not None}
            if not valid:break
        if not valid:continue
        dd=digits(gray,{'beams':[b for b,d in subgroup_beams],'unit':u});dg={d['beam_id']:d for d in dd if d['classification'].get('accepted')}
        explicit=[]
        for b,data in subgroup_beams:
            d=dg.get(b['id'])
            if d is None:continue
            count=len(data['attacks']);number=d['classification']['value']
            if count!=number or number not in[3,5,6,7]:valid=False;break
            normal=2**(number.bit_length()-1)
            if normal==number:continue
            data.update(fixed=True,ratio=[number,normal],digit=d);explicit.append(data)
        # A source printed numeral is mandatory for this conservative path;
        # repeated/omitted groups still require independent time columns.
        if not valid or not explicit:continue
        # All un-beamed original roles require actual standalone flag proof.
        for i,n in nn:
            if i in covered:continue
            a=assignments.get(i)
            if a is None or a['assignment_ambiguous']or a.get('reading_order_conflict'):valid=False;break
            h=a['head'];up=not n['token']['position'][-1:].isdigit();proof=flag(gray,h,segmentation['staffs'][a['staff_index']],u,up)
            if proof is None or not proof['accepted']or proof['level']!=1 or n['node'].findtext('type')!='eighth':valid=False;break
            if n['node'].find('dot')is not None:valid=False;break
            attack={'x':h['center'][0],'stem_x':proof['source_stem']['x'],'heads':[{'head_id':a['head_id'],'note_ordinal':i,'raw_step':n['step'],'raw_octave':n['octave']}],'level':1,'stem_direction':'up'if up else'down'}
            units.append({'context':(pi,mi,n['staff'],n['voice'],a['staff_index'],n['clef']),'attacks':[attack],'beam_id':None,'written':'1/2','ratio':None,'fixed':True,'flag':proof});covered.add(i)
        if not valid or covered!={i for i,n in nn}:continue
        # Each original note must be used once, including all chord members.
        ordinals=[h['note_ordinal']for unit in units for a in unit['attacks']for h in a['heads']if h['note_ordinal']is not None]
        if len(ordinals)!=len(set(ordinals)):continue
        streams={staff:sorted([v for v in units if v['context'][2]==staff],key=lambda v:v['attacks'][0]['x'])for staff in['1','2']};anchors=[];scheduled=[];anchor_audit=[]
        def duration(v):return F(v['written'])*(F(v['ratio'][1],v['ratio'][0])if v['ratio']else 1)
        def add_anchor(x,time,basis):
            near={t for xx,t in anchors if abs(xx-x)<.4*u}
            if near and near!={time}:return False
            anchors.append((x,time));anchor_audit.append({'x':x,'time':str(time),'basis':basis});return True
        for staff,stream in streams.items():
            if not all(v['fixed']for v in stream):continue
            if sum((duration(v)*len(v['attacks'])for v in stream),F(0))!=meter:continue
            current=F(0)
            for unit in stream:
                d=duration(unit)
                for j,a in enumerate(unit['attacks']):
                    if not add_anchor(a['x'],current+j*d,'complete_source_backbone'):valid=False;break
                unit.update(start=str(current),duration=str(d));scheduled.append(unit);current+=d*len(unit['attacks'])
        if not valid or not anchors:continue
        pending=[v for v in units if v not in scheduled]
        for iteration in range(len(pending)+1):
            changed=False
            for unit in list(pending):
                xx=unit['attacks'][0]['x'];start={t for x,t in anchors if abs(x-xx)<.4*u}
                if len(start)!=1:continue
                start=next(iter(start));stream=streams[unit['context'][2]];index=stream.index(unit);nextx=stream[index+1]['attacks'][0]['x']if index+1<len(stream)else None
                if unit['fixed']:
                    d=duration(unit);end=start+d*len(unit['attacks'])
                    if end>meter or nextx is None and end!=meter:valid=False;break
                    if nextx is not None and not add_anchor(nextx,end,'next_source_role_after_printed_value'):valid=False;break
                else:
                    ends={meter}if nextx is None else{t for x,t in anchors if abs(x-nextx)<.4*u}
                    if len(ends)!=1:continue
                    end=next(iter(ends));d=(end-start)/len(unit['attacks']);scale=F(unit['written'])/d if d>0 else 0
                    if not F(1)<=scale<=F(2)or scale.numerator>16:valid=False;break
                    normal=F(len(unit['attacks']))/scale
                    unit['ratio']=None if scale==1 else[len(unit['attacks']),int(normal)]if normal.denominator==1 else[scale.numerator,scale.denominator]
                    unit['ratio_inferred_from_columns']=True
                unit.update(start=str(start),duration=str(d));scheduled.append(unit);pending.remove(unit);changed=True
            if not valid or not changed:break
        if not valid or pending:
            review.append({'part':pi,'measure':mi,'reason':'unresolved_or_conflicting_source_clock'});continue
        recovered=[]
        for unit in scheduled:
            for attack in unit['attacks']:
                for head in attack['heads']:
                    ni=head['note_ordinal']
                    if ni is not None:
                        n=notes[ni];head['pitch']=[n['step'],n['alter'],n['octave']]
                        if ni in pitch_edits:
                            edit=pitch_edits[ni];head['pitch']=[edit['new_step'],edit['new_alter'],edit['new_octave']];head['pitch_proof']=edit
                        continue
                    # An omitted repeated chord member inherits the exact
                    # sounding role of identical source lattice heads on the
                    # same complete rail. No new octave-state interpretation.
                    matches=[h for a in unit['attacks']for h in a['heads']if h['note_ordinal']is not None and(h['raw_step'],h['raw_octave'])==(head['raw_step'],head['raw_octave'])]
                    pitches={(notes[h['note_ordinal']]['step'],notes[h['note_ordinal']]['alter'],notes[h['note_ordinal']]['octave'])for h in matches}
                    if len(pitches)!=1:valid=False;break
                    source_head=segmentation['heads'][head['head_id']];prev=[segmentation['heads'][h['head_id']]for a in unit['attacks']for h in a['heads']if a['x']<attack['x']-.4*u and(h['raw_step'],h['raw_octave'])==(head['raw_step'],head['raw_octave'])]
                    if not prev:valid=False;break
                    prior=max(prev,key=lambda h:h['center'][0]);left=prior['center'][0]+prior['size'][0]/2+.1*u
                    # A down-stem chord's oval can extend farther right than
                    # a rotated mask's width. Include every actual head-row
                    # ink run belonging to that previous lobe in the bound.
                    px,py=prior['center'];endpoints=[]
                    from beam_graph import runs
                    for yy in range(round(py-.3*u),round(py+.3*u)+1):
                        xa=round(px-.8*u);xb=round(px+1.2*u)
                        for a0,b0 in runs(gray[yy,xa:xb]<150):
                            if a0+xa<=px<=b0+xa and b0-a0>.5*u and b0+xa<xb:endpoints.append(b0+xa)
                    if endpoints:left=max(left,float(np.quantile(endpoints,.9))+.1*u)
                    glyph=GlyphReader(glyph_model).read(gray,[source_head],u,{0:left})[0]
                    if glyph['kind']!='none':valid=False;break
                    head['pitch']=list(next(iter(pitches)));head['inherited_from_same_source_lattice_heads']=[h['head_id']for h in matches];head['glyph']=glyph;recovered.append(head)
                if not valid:break
            if not valid:break
        if not valid:continue
        proposals.append({'part':pi,'measure':mi,'meter':str(meter),'units':scheduled,'anchors':anchor_audit,'baseline_roles':len(nn),'output_roles':sum(len(a['heads'])for v in scheduled for a in v['attacks']),'recovered_heads':recovered,'reference_used':False,'model_onsets_used_for_clock':False,'octave_scope_ownership_certified':False})
    return {'proposals':proposals,'review':review,'source_beams':beam_sources,'primary':str(primary),'source':str(image),'reference_used':False}

def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();original=read_notes(ET.parse(p['primary']).getroot());changes=[]
    for pi,part in enumerate(root.findall('part'),1):
        pp=[v for v in p['proposals']if v['part']==pi]
        if not pp:continue
        grid=math.lcm(*(int(d.text)for d in part.findall('measure/attributes/divisions')),
                      *(F(v[k]).denominator for pr in pp for v in pr['units']for k in['start','duration']))
        old_div=1
        for m in part.findall('measure'):
            for c in m:
                if c.tag=='attributes'and c.findtext('divisions'):old_div=int(c.findtext('divisions'))
                for e in c.iter():
                    if e.tag in['duration','offset']and e.text:
                        value=F(e.text)*grid/old_div;assert value.denominator==1;e.text=str(int(value))
                    elif e.tag=='divisions':e.text=str(grid)
        for pr in pp:
            m=part.findall('measure')[pr['measure']-1];prefix=[c for c in m if c.tag not in['note','forward','backup','barline']];tail=m.findall('barline');children=prefix;cursor=F(0)
            for staff in['1','2']:
                stream=sorted([v for v in pr['units']if v['context'][2]==staff],key=lambda v:F(v['start']));voice=stream[0]['context'][3]
                if cursor:bk=ET.Element('backup');ET.SubElement(bk,'duration').text=str(int(cursor*grid));children.append(bk)
                cursor=F(0)
                all_attacks=[(v,j,a)for v in stream for j,a in enumerate(v['attacks'])]
                for index,(unit,j,a)in enumerate(all_attacks):
                    start=F(unit['start'])+j*F(unit['duration']);assert start==cursor
                    for hi,h in enumerate(a['heads']):
                        if h['note_ordinal']is not None:n=copy.deepcopy(original[h['note_ordinal']]['node'])
                        else:
                            n=ET.Element('note');ET.SubElement(n,'pitch');ET.SubElement(n,'voice').text=voice;ET.SubElement(n,'staff').text=staff
                        pitch=n.find('pitch');pitch[:]=[]
                        for tag,v in zip(['step','alter','octave'],h['pitch']):ET.SubElement(pitch,tag).text=str(v)
                        for tag in['chord','duration','type','dot','time-modification','beam','stem']:
                            for e in n.findall(tag):n.remove(e)
                        for ns in n.findall('notations'):
                            for e in ns.findall('tuplet'):ns.remove(e)
                        if hi:ET.SubElement(n,'chord')
                        ET.SubElement(n,'duration').text=str(int(F(unit['duration'])*grid));typename={1:'eighth',2:'16th',3:'32nd',4:'64th'}[a['level']];ET.SubElement(n,'type').text=typename;ET.SubElement(n,'stem').text=a['stem_direction']
                        if unit['ratio']:
                            tm=ET.SubElement(n,'time-modification');ET.SubElement(tm,'actual-notes').text=str(unit['ratio'][0]);ET.SubElement(tm,'normal-notes').text=str(unit['ratio'][1]);ET.SubElement(tm,'normal-type').text=typename
                            if hi==0 and j in[0,len(unit['attacks'])-1]:
                                ns=n.find('notations')
                                if ns is None:ns=ET.SubElement(n,'notations')
                                ET.SubElement(ns,'tuplet',{'number':'1','type':'start'if j==0 else'stop','bracket':'no','show-number':'none'if unit.get('ratio_inferred_from_columns')else'actual'})
                        # Beam grouping belongs on the attack's first chord
                        # member. Repeating begin/end on each chord member
                        # creates nested beams/chords in independent importers.
                        if unit['beam_id']is not None and hi==0:
                            for level in range(1,a['level']+1):
                                left=index>0 and all_attacks[index-1][0]['beam_id']==unit['beam_id']and all_attacks[index-1][2]['level']>=level;right=index+1<len(all_attacks)and all_attacks[index+1][0]['beam_id']==unit['beam_id']and all_attacks[index+1][2]['level']>=level
                                ET.SubElement(n,'beam',{'number':str(level)}).text='continue'if left and right else'end'if left else'begin'if right else'forward hook'
                        children.append(n)
                    cursor+=F(unit['duration'])
                assert cursor==F(pr['meter'])
            children.extend(tail);m[:]=children;changes.append({'part':pi,'measure':pr['measure'],'source_roles':pr['output_roles'],'complete_source_clock':True})
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);normalize(output,output);return {'changed_measures':changes,'reference_used':False}
