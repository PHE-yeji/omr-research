"""Experimental source-backed polyphonic schedule.

No score/measure names, target counts or reference paths occur in recognition.
Printed beam values and complete ordinary voices establish exact-time columns.
An omitted tuplet ratio is admitted only between two established columns.
This is deliberately narrower than arbitrary polyphonic OMR.
"""
import collections,copy,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_clock import head_ink
from source_cadenza import key_alter
from ledger_pitch import read as ledger
from glyph_reader import GlyphReader
from normalize_musicxml import normalize
from xml_events import analyze
from source_continuous_stacks import read as rails
from source_backbone_values import read as value,stem
from sloped_stacks import read as stack
from dual_stem_values import read as dual

WRITTEN={'quarter':F(1),'eighth':F(1,2),'16th':F(1,4),'32nd':F(1,8),'64th':F(1,16)}

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model):
    gray=cv2.imread(str(image),0);tt=json.loads(Path(tokens).read_text());root=ET.parse(primary).getroot()
    notes,reject=align(root,tt)
    if reject:raise ValueError('Exact baseline token provenance required')
    offsets={};offset=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=offset;offset+=int(p.findtext('measure/attributes/staves','1'))
    assignments,_=assign(notes,segmentation,spans,gray,offset,offsets,written_index)
    owned={a['head_id']:(i,n,a)for i,n in enumerate(notes)if(i in assignments)for a in[assignments[i]]if not a['assignment_ambiguous']and not a.get('reading_order_conflict')}
    u=beams['unit'];groups=[];review=[];stats,_=analyze(primary)
    for b in beams['beams']:
        aa=sorted(b['attacks'],key=lambda a:a['stem_x'])
        if len(aa)<3 or any(len(a['head_ids'])!=1 for a in aa):continue
        ids=[a['head_ids'][0]for a in aa]
        if len(set(ids))!=len(ids):continue
        mapped=[owned[h]for h in ids if h in owned]
        modes=collections.Counter((n['part'],n['measure'],n['staff'],n['voice'],a['staff_index'])for i,n,a in mapped)
        if not modes:continue
        context,num=modes.most_common(1)[0]
        if num<len(aa)-1 or num<2:continue
        # All ordinary assignments in a group must agree except a physical
        # shared head carrying two independent stem roles.
        proof=rails(gray,b,u)
        if proof is None or proof['count']<2:continue
        rr=proof['actual_rails'];slope=rr[0]['slope'];mid=(aa[0]['stem_x']+aa[-1]['stem_x'])/2
        intercept=float(np.median([r['slope']*mid+r['intercept']for r in rr]))-slope*mid
        counts=[stack(gray,a['stem_x'],slope*a['stem_x']+intercept,slope,u)['count']for a in aa]
        runs=[]
        for j,count in enumerate(counts):
            if not runs or count!=counts[runs[-1][-1]]:runs.append([])
            runs[-1].append(j)
        for run in runs:
            if len(run)<3 or counts[run[0]]<2:continue
            sub={**b,'attacks':[aa[j]for j in run]};pr=rails(gray,sub,u)
            if pr is None or pr['count']!=counts[run[0]]:continue
            subids=[ids[j]for j in run];rows=[];valid=True
            for h in subids:
                head=segmentation['heads'][h]
                if not head_ink(gray,{'head':head},u)['accepted']:valid=False;break
                current=owned.get(h)
                if current and(current[1]['part'],current[1]['measure'],current[1]['staff'],current[1]['voice'],current[2]['staff_index'])==context:
                    ni,n,a=current;rows.append({'head_id':h,'note_ordinal':ni,'role':'existing'})
                elif current:
                    # The missing second role of a unison must already have
                    # a baseline token, and both source stems must be real.
                    choices=[(i,n)for i,n in enumerate(notes)if i not in assignments and(n['part'],n['measure'],n['staff'],n['voice'])==context[:4]
                             and(n['step'],n['alter'],n['octave'])==(current[1]['step'],current[1]['alter'],current[1]['octave'])
                             and n['token'].get('image_coordinates')and abs(n['token']['image_coordinates'][0]-head['center'][0])<u
                             and abs(n['token']['image_coordinates'][1]-head['center'][1])<4*u]
                    d=dual(gray,current[2],segmentation['staffs'][context[4]],sub,u)
                    if len(choices)!=1 or d is None or d['up_beam_count']!=pr['count']:valid=False;break
                    rows.append({'head_id':h,'note_ordinal':choices[0][0],'role':'shared_head','actual_two_stems':d})
                else:
                    # Missing head: its actual pitch and accidental are read
                    # later; surrounding roles must establish its own stream.
                    rows.append({'head_id':h,'note_ordinal':None,'role':'recovered_head'})
            if not valid:continue
            groups.append({'beam_id':b['id'],'context':context,'rows':rows,'beam_count':pr['count'],
                           'proof':pr,'stem_direction':sub['attacks'][0]['heads'][0]['stem_direction']})
    # Duplicate hypotheses never create extra notes. Keep a unique set of
    # physical contacts; conflicting ownership with another set is rejected.
    unique={}
    for g in groups:
        key=tuple(r['head_id']for r in g['rows'])
        if key not in unique or g['proof']['count']>unique[key]['proof']['count']:unique[key]=g
    groups=list(unique.values())
    # A short Hough hypothesis may be only a prefix of the same complete
    # continuous source stack. Its shorter span supplies no new boundary.
    groups=[g for g in groups if not any(g['context']==q['context']and g['beam_count']==q['beam_count']and
             {r['head_id']for r in g['rows']}<{r['head_id']for r in q['rows']}for q in groups)]
    permeasure=collections.defaultdict(list)
    for g in groups:permeasure[g['context'][:2]].append(g)
    proposals=[]
    for (pi,mi),gg in permeasure.items():
        source_measure=root.findall('part')[pi-1].findall('measure')[mi-1]
        times=[t for t in stats['time_changes']if t['part']==pi and t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        time=times[-1]
        if not str(time['beats']).isdigit()or not str(time['beat_type']).isdigit():continue
        meter=F(int(time['beats'])*4,int(time['beat_type']))
        nn=[(i,n)for i,n in enumerate(notes)if(n['part'],n['measure'])==(pi,mi)]
        if max((F(n['onset'])+F(n['duration'])for i,n in nn),default=F(0))<=meter:continue
        # Dense beamed voice plus a distinct, complete ordinary backbone.
        group_ord={r['note_ordinal']for g in gg for r in g['rows']if r['note_ordinal']is not None}
        grouped_heads=[r['head_id']for g in gg for r in g['rows']]
        if len(grouped_heads)!=len(set(grouped_heads)):continue
        dense=collections.Counter(g['context'][3]for g in gg for r in g['rows'])
        if max(dense.values(),default=0)<12:continue
        # Pitched-token alignment does not certify rest glyphs. Until rests
        # join this source clock, never replace a measure containing one.
        if any(n.find('rest')is not None for n in source_measure.findall('note')):
            review.append({'part':pi,'measure':mi,'reason':'source_rest_roles_not_supported'});continue
        ordinary=[];valid=True
        for i,n in nn:
            if i in group_ord:continue
            a=assignments.get(i)
            if a is None or n['grace']or n['node'].find('time-modification')is not None or n['node'].findtext('type')not in WRITTEN:valid=False;break
            # Decoder slot supplies a proposed stem role, never its value.
            up=n['token']['position'].rstrip('0123456789')in['upper','lower']and n['token']['position'][-1:]not in['2','4']
            proof=value(gray,a['head'],segmentation['staffs'][a['staff_index']],u,up,n['node'].findtext('type'),len(n['node'].findall('dot')))
            if proof is None:valid=False;break
            d=WRITTEN[proof['type']]*sum((F(1,2**j)for j in range(len(proof['dots'])+1)),F(0))
            ordinary.append({'note_ordinal':i,'head_id':a['head_id'],'x':a['head']['center'][0],'voice':n['voice'],'duration':str(d),'proof':proof})
        if not valid:
            review.append({'part':pi,'measure':mi,'reason':'unproved_backbone_value'});continue
        # Simultaneous physical heads with shared stem form one chord attack.
        streams=collections.defaultdict(list)
        for r in ordinary:streams[r['voice']].append(r)
        attacks={}
        for v,rr in streams.items():
            cc=[]
            for r in sorted(rr,key=lambda r:r['x']):
                if cc and abs(r['x']-cc[-1][0]['x'])<.3*u:cc[-1].append(r)
                else:cc.append([r])
            if any(len({r['duration']for r in c})!=1 for c in cc):valid=False;break
            attacks[v]=cc
        if not valid:continue
        anchors=[];schedule={};anchor_audit=[]
        def add_anchor(x,t,basis):
            near=[a for a in anchors if abs(a[0]-x)<.4*u]
            if near and any(a[1]!=t for a in near):return False
            anchors.append((x,t));anchor_audit.append({'x':x,'time':str(t),'basis':basis});return True
        # No missing rests are manufactured: complete ordinary streams must
        # cover the bar exactly to independently anchor the time origin.
        for v,cc in attacks.items():
            if any(g['context'][3]==v for g in gg):continue
            total=sum((F(c[0]['duration'])for c in cc),F(0))
            if total!=meter:continue
            t=F(0)
            for c in cc:
                if not add_anchor(float(np.mean([r['x']for r in c])),t,'complete_source_backbone'):valid=False;break
                for r in c:schedule[r['note_ordinal']]={'onset':str(t),'duration':r['duration'],'ratio':None,'type':r['proof']['type']}
                t+=F(c[0]['duration'])
        if not valid or len(anchors)<2:continue
        pending=[r for r in ordinary if r['note_ordinal']not in schedule]
        pending_groups=list(gg);planned_groups=[]
        for iteration in range(len(ordinary)+len(gg)+1):
            changed=False
            for r in list(pending):
                match={t for x,t in anchors if abs(x-r['x'])<.4*u}
                if len(match)!=1:continue
                start=next(iter(match));end=start+F(r['duration'])
                if end>meter:valid=False;break
                schedule[r['note_ordinal']]={'onset':str(start),'duration':r['duration'],'ratio':None,'type':r['proof']['type']};pending.remove(r);changed=True
                # The next attack in that same source stem role must begin
                # exactly at this end; groups are still independent objects.
                nextx=[q['x']for q in ordinary if q['voice']==r['voice']and q['x']>r['x']+.4*u]
                nextx += [segmentation['heads'][g['rows'][0]['head_id']]['center'][0]for g in gg if g['context'][3]==r['voice']and segmentation['heads'][g['rows'][0]['head_id']]['center'][0]>r['x']+.4*u]
                if nextx and not add_anchor(min(nextx),end,'same_source_role_after_printed_value'):valid=False;break
            if not valid:break
            for g in list(pending_groups):
                xs=[segmentation['heads'][r['head_id']]['center'][0]for r in g['rows']];match={t for x,t in anchors if abs(x-xs[0])<.4*u}
                later=[q for q in gg if q['context'][3]==g['context'][3]and segmentation['heads'][q['rows'][0]['head_id']]['center'][0]>xs[-1]+.4*u]
                laterx=[segmentation['heads'][q['rows'][0]['head_id']]['center'][0]for q in later]
                laterx += [r['x']for r in ordinary if r['voice']==g['context'][3]and r['x']>xs[-1]+.4*u]
                endmatch={meter}if not laterx else{t for x,t in anchors if abs(x-min(laterx))<.4*u}
                if len(match)!=1 or len(endmatch)!=1:continue
                start,end=next(iter(match)),next(iter(endmatch))
                if end<=start or end>meter:valid=False;break
                written=F(1,2**g['beam_count']);d=(end-start)/len(xs);scale=written/d
                # Require familiar bounded compression, with both endpoints
                # established independently. No image-width time guessing.
                if not F(1)<=scale<=F(2)or scale.numerator>16 or scale.denominator>16:valid=False;break
                normal=F(len(xs))/scale
                ratio=None if scale==1 else([len(xs),int(normal)]if normal.denominator==1 else[scale.numerator,scale.denominator])
                pg={**g,'start':str(start),'end':str(end),'duration':str(d),'ratio':ratio,'type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[g['beam_count']]}
                for j,r in enumerate(g['rows']):
                    key=r['note_ordinal']if r['note_ordinal']is not None else'head:'+str(r['head_id'])
                    schedule[key]={'onset':str(start+j*d),'duration':str(d),'ratio':ratio,'type':pg['type']}
                planned_groups.append(pg);pending_groups.remove(g);changed=True
            if not valid or not changed:break
        if not valid or pending or pending_groups:
            review.append({'part':pi,'measure':mi,'reason':'incomplete_or_conflicting_source_time_columns','pending_ordinary':len(pending),'pending_groups':len(pending_groups)});continue
        # Every original role survives; recovery needs source pitch plus a
        # fresh classifier proving absence of an intervening accidental.
        if not{ i for i,n in nn}<=set(schedule):continue
        recovery=[]
        for g in planned_groups:
            clefs={tuple(notes[r['note_ordinal']]['clef'])for r in g['rows']if r['note_ordinal']is not None}
            if len(clefs)!=1:valid=False;break
            clef=next(iter(clefs));si=g['context'][4]
            for j,r in enumerate(g['rows']):
                if r['note_ordinal']is not None:continue
                h=segmentation['heads'][r['head_id']];geo=ledger(h,segmentation['staffs'][si],clef,gray)
                if geo['residual']>.25 or any(s['staff_index']==si and s.get('confirmed')and s['x_start']<=h['center'][0]<=s['x_end']for s in spans):valid=False;break
                idx=geo['index'];step='CDEFGAB'[idx%7];octave=idx//7
                previous=[other['center'][0]for other in segmentation['heads']if
                          other['center'][0]<h['center'][0]-.4*u and abs(other['center'][1]-h['center'][1])<2*u]
                boundary=max(previous)+.15*u if previous else h['center'][0]-3*u
                # The preceding up-stem can extend to the right of its head
                # and imitate a flat in the next event's broad CNN window.
                contacts=[a['stem_x']for q in gg if q['context'][2:]==g['context'][2:]for a in beams['beams'][q['beam_id']]['attacks']
                          if a['stem_x']<h['center'][0]-.65*u and any(abs(segmentation['heads'][hi]['center'][1]-h['center'][1])<2*u for hi in a['head_ids'])]
                if contacts:boundary=max(boundary,max(contacts)+.15*u)
                # Reader's public API evaluates a list of head objects.
                glyph=GlyphReader(glyph_model).read(gray,[h],u,{0:boundary})[0]
                if glyph['kind']!='none':
                    review.append({'part':pi,'measure':mi,'reason':'missing_head_accidental_not_clear','head_id':r['head_id'],'glyph':glyph});valid=False;break
                keys=[int(k.text)for m in root.findall('part')[pi-1].findall('measure')[:mi]for k in m.findall('attributes/key/fifths')];fifths=keys[-1]if keys else 0
                preceding=[n for i,n in nn if n['staff']==g['context'][2]and(n['step'],n['octave'])==(step,octave)and n['token']['image_coordinates'][0]<h['center'][0]-.4*u]
                alters={n['alter']for n in preceding};alter=key_alter(step,fifths)
                if len(alters)>1:valid=False;break
                if alters:alter=next(iter(alters))
                recovery.append({'head_id':r['head_id'],'pitch':[step,alter,octave],'geometry':geo,'glyph':glyph,'voice':g['context'][3],'staff':g['context'][2]})
        if not valid:continue
        proposals.append({'part':pi,'measure':mi,'meter':str(meter),'ordinary':ordinary,'groups':planned_groups,'schedule':schedule,
                          'anchors':anchor_audit,'recovery':recovery,'baseline_roles':len(nn),'output_roles':len(schedule)})
    return {'proposals':proposals,'review':review,'source_groups':groups,'reference_used':False,'primary':str(primary),'source':str(image)}

def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();base=ET.parse(p['primary']).getroot()
    # Align again solely to find original note objects; no reference is read.
    # Indices here follow score_mapping.read_notes (pitched notes only).
    from score_mapping import read_notes
    nn=read_notes(base)
    for pi,part in enumerate(root.findall('part'),1):
        proposals=[v for v in p['proposals']if v['part']==pi]
        if not proposals:continue
        grid=math.lcm(*(int(e.text)for e in part.findall('measure/attributes/divisions')),
                      *(F(v[k]).denominator for pr in proposals for v in pr['schedule'].values()for k in['onset','duration']))
        division=1
        for m in part.findall('measure'):
            for c in m:
                if c.tag=='attributes'and c.findtext('divisions'):division=int(c.findtext('divisions'))
                for e in c.iter():
                    if e.tag in['duration','offset']and e.text:
                        converted=F(e.text)*grid/division
                        assert converted.denominator==1,'Exact event grid required'
                        e.text=str(int(converted))
                    elif e.tag=='divisions':e.text=str(grid)
        for pr in proposals:
            m=part.findall('measure')[pr['measure']-1];streams=collections.defaultdict(list)
            groupinfo={r['note_ordinal']if r['note_ordinal']is not None else'head:'+str(r['head_id']):(g,j)for g in pr['groups']for j,r in enumerate(g['rows'])}
            recover={r['head_id']:r for r in pr['recovery']}
            for key,s in pr['schedule'].items():
                if isinstance(key,str)and key.isdigit():key=int(key)
                if isinstance(key,int):n=copy.deepcopy(nn[key]['node'])
                else:
                    rr=recover[int(key.split(':')[1])];n=ET.Element('note');pitch=ET.SubElement(n,'pitch')
                    for tag,v in zip(['step','alter','octave'],rr['pitch']):ET.SubElement(pitch,tag).text=str(v)
                    ET.SubElement(n,'voice').text=rr['voice'];ET.SubElement(n,'staff').text=rr['staff']
                for tag in['chord','duration','type','dot','time-modification','beam']:
                    for e in n.findall(tag):n.remove(e)
                for notations in n.findall('notations'):
                    for e in notations.findall('tuplet'):notations.remove(e)
                ET.SubElement(n,'duration').text=str(int(F(s['duration'])*grid));ET.SubElement(n,'type').text=s['type']
                if key not in groupinfo:
                    original=nn[key]['node']
                    for dot in original.findall('dot'):n.append(copy.deepcopy(dot))
                elif s['ratio']:
                    tm=ET.SubElement(n,'time-modification');ET.SubElement(tm,'actual-notes').text=str(s['ratio'][0]);ET.SubElement(tm,'normal-notes').text=str(s['ratio'][1]);ET.SubElement(tm,'normal-type').text=s['type']
                    g,j=groupinfo[key];notation=n.find('notations')
                    if notation is None:notation=ET.SubElement(n,'notations')
                    if j in[0,len(g['rows'])-1]:ET.SubElement(notation,'tuplet',{'number':'1','type':'start'if j==0 else'stop','bracket':'no','show-number':'none'})
                if key in groupinfo:
                    g,j=groupinfo[key]
                    for level in range(1,g['beam_count']+1):ET.SubElement(n,'beam',{'number':str(level)}).text='begin'if j==0 else'end'if j==len(g['rows'])-1 else'continue'
                streams[n.findtext('voice','1')].append((F(s['onset']),n,key))
            # Retain contextual/expressive elements and the original meter.
            prefix=[c for c in m if c.tag not in['note','backup','forward','barline']];tail=[c for c in m if c.tag=='barline']
            # Undo only the earlier free-cadenza export's artificial meter.
            # The actual source schedule is measured in the inherited meter.
            for attrs in [c for c in prefix if c.tag=='attributes']:
                for time in attrs.findall('time'):
                    if time.find('senza-misura')is None:continue
                    inherited=[t for bm in base.findall('part')[pi-1].findall('measure')[:pr['measure']]for t in bm.findall('attributes/time')]
                    if not inherited:raise ValueError('Measured source context required')
                    at=list(attrs).index(time);attrs.remove(time);replacement=copy.deepcopy(inherited[-1]);replacement.set('print-object','no');attrs.insert(at,replacement)
            original_measure=base.findall('part')[pi-1].findall('measure')[pr['measure']-1]
            if 'implicit'in original_measure.attrib:m.set('implicit',original_measure.get('implicit'))
            else:m.attrib.pop('implicit',None)
            children=prefix;cursor=F(0)
            for voice,rr in sorted(streams.items()):
                if cursor:
                    bk=ET.Element('backup');ET.SubElement(bk,'duration').text=str(int(cursor*grid));children.append(bk)
                cursor=F(0);last_onset=None
                for onset,n,key in sorted(rr,key=lambda r:(r[0],str(r[2]))):
                    if onset==last_onset:ET.SubElement(n,'chord')
                    else:
                        if onset<cursor:raise ValueError('Overlapping source roles in one voice')
                        if onset>cursor:
                            fw=ET.Element('forward');ET.SubElement(fw,'duration').text=str(int((onset-cursor)*grid));ET.SubElement(fw,'voice').text=voice;ET.SubElement(fw,'staff').text=n.findtext('staff','1');children.append(fw)
                        cursor=onset+F(n.findtext('duration'))/grid
                    children.append(n);last_onset=onset
            children.extend(tail);m[:]=children
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);normalize(output,output)
    return {'changed_measures':[(p['part'],p['measure'])for p in p['proposals']],'reference_used':False}
