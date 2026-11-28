"""Conservative complete source clock for explicit tuplets with small ornaments.

All physical stem roles must fill the measured bar independently. Rest glyphs
are reread from generic fonts. Decoder onsets/durations are used only to bind
the untouched baseline to a current candidate, never to schedule source notes.
"""
import collections,copy,json,math,sys,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction as F
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_backbone_values import read as value,stem
from source_continuous_stacks import read as rails
from beam_graph import physical_line
from octave_lines import staff_lines
from ledger_pitch import read as ledger
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from tuplet_digits import detect as digits
from source_clock import head_ink
from normalize_musicxml import normalize
from voice_serialization import canonicalize
from xml_events import analyze
from source_flag_values import read as flag
from source_rest_values import read as rests
WRITTEN={'quarter':F(1),'eighth':F(1,2),'16th':F(1,4),'32nd':F(1,8),'64th':F(1,16),'128th':F(1,32)}
def read_value(gray,h,staff,u):
    candidates=[]
    for up in [True,False]:
        ss=stem(gray,h,u,up)
        if ss is None:continue
        fp=flag(gray,h,staff,u,up)
        if fp and fp['accepted']:
            candidates.append({'up':up,'stem':ss,'type':{1:'eighth',2:'16th',3:'32nd'}[fp['level']],'dots':0,'flag':fp,'beam_level':0});continue
        vv=[]
        for kind in WRITTEN:
            if kind=='128th':continue
            for dots in [0,1]:
                proof=value(gray,h,staff,u,up,kind,dots)
                if proof:vv.append({'up':up,'stem':ss,'type':kind,'dots':dots,'value_proof':proof,'beam_level':proof['stack']['count']})
        if len(vv)==1:candidates+=vv
    return candidates[0]if len(candidates)==1 else None

def plan(image,primary,tokens,segmentation,beams,spans):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact baseline token provenance required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[],'reference_used':False}
    assigned,_=assign(notes,segmentation,spans,gray,2,{1:0},written_index);stats,_=analyze(primary);u=beams['unit'];proposals=[];review=[]
    for mi,m in enumerate(root.findall('part/measure'),1):
        nn=[(i,n)for i,n in enumerate(notes)if n['part']==1 and n['measure']==mi]
        if not any(n['grace']for i,n in nn)or not any(c.find('rest')is not None for c in m.findall('note')):continue
        if len({n['voice']for i,n in nn})<3:continue
        times=[t for t in stats['time_changes']if t['part']==1 and t['measure_index']<=mi and str(t['beats']).isdigit()and str(t['beat_type']).isdigit()]
        if not times:continue
        meter=F(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));rows=[];valid=True
        for i,n in nn:
            a=assigned.get(i)
            if a is None or a['assignment_ambiguous']:valid=False;break
            h=a['head'];si=a['staff_index'];geo=ledger(h,segmentation['staffs'][si],n['clef'],gray)
            if not head_ink(gray,{'head':h},u)['accepted']or geo is None or geo['residual']>.25 or('CDEFGAB'[geo['index']%7],geo['index']//7)!=(n['step'],n['octave']):valid=False;break
            vp=read_value(gray,h,segmentation['staffs'][si],u)
            if vp is None:valid=False;break
            small=max(h['size'])<.8*u and min(h['size'])<.65*u
            if small and(not n['grace']or vp['beam_level']!=2 or vp['stem']['length_spaces']>3.2):valid=False;break
            rows.append({'note_ordinal':i,'token_index':n['token']['token_index'],'head_id':a['head_id'],'staff':n['staff'],'staff_index':si,'voice':n['voice'],'x':h['center'][0],'y':h['center'][1],'pitch':[n['step'],n['alter'],n['octave']],'small':small,'was_grace':n['grace'],'value':vp,'type':vp['type'],'dots':vp['dots'],'ratio':None})
        if not valid:review.append({'measure':mi,'reason':'unproved_note_identity_or_source_value'});continue
        # Complete existing beams are revalidated after excluding contacts
        # whose claimed stem cannot exist in that source direction.
        byhead={r['head_id']:r for r in rows};groups=[];supported=set()
        for beam in beams['beams']:
            sub=copy.deepcopy(beam)
            for a in sub['attacks']:
                a['heads']=[h for h in a['heads']if h['head_id']in byhead and(h['stem_direction']=='up')==byhead[h['head_id']]['value']['up']and abs(h.get('stem_x',a['stem_x'])-byhead[h['head_id']]['value']['stem']['x'])<.3*u]
                a['head_ids']=[h['head_id']for h in a['heads']]
            sub['attacks']=[a for a in sub['attacks']if a['heads']]
            if len(sub['attacks'])<2:continue
            proof=rails(gray,sub,u)
            if proof is None:continue
            ids={h['head_id']for a in sub['attacks']for h in a['heads']}
            if len({byhead[h]['small']for h in ids})!=1 or len({byhead[h]['voice']for h in ids if not byhead[h]['small']})>1:continue
            supported|=ids;groups.append({'beam':sub,'proof':proof,'head_ids':sorted(ids)})
        # Short two-head groups can be absent from a whole-page Hough graph.
        # Their independently located stem ends still need an actual thick
        # continuous ink rail. Equal x proximity alone never proves a beam.
        pairs=[]
        for j,r in enumerate(rows):
            if r['head_id']in supported or not r['value']['beam_level']:continue
            choices=[]
            for q in rows:
                if q is r or q['staff_index']!=r['staff_index']or q['small']!=r['small']or q['value']['up']!=r['value']['up']or not q['value']['beam_level']:continue
                if not .6*u<q['x']-r['x']<4*u:continue
                if not r['small']and r['voice']!=q['voice']:continue
                a=r['value']['stem'];b=q['value']['stem'];slope=(b['free_y']-a['free_y'])/(b['x']-a['x'])
                if abs(slope)>.5:continue
                proof=physical_line((gray<130).astype('uint8')*255,[a['x'],a['free_y'],b['x'],b['free_y']],u)
                if proof:choices.append((q['x']-r['x'],q,proof))
            if choices:
                _,q,proof=min(choices,key=lambda t:t[0]);supported|={r['head_id'],q['head_id']};pairs.append({'heads':[r['head_id'],q['head_id']],'actual_rail':proof})
        if any(r['value']['beam_level']and r['head_id']not in supported for r in rows):review.append({'measure':mi,'reason':'unproved_complete_beam_contact','heads':[r['head_id']for r in rows if r['value']['beam_level']and r['head_id']not in supported]});continue
        # Small-note groups attach by source reading order to the following
        # ordinary role. A normal-sized beam member cannot remain a grace.
        smallgroups=[]
        for staff in ['1','2']:
            small=sorted([r for r in rows if r['staff']==staff and r['small']],key=lambda r:r['x']);normal=sorted([r for r in rows if r['staff']==staff and not r['small']],key=lambda r:r['x']);clusters=[]
            for r in small:
                if not clusters or r['x']-clusters[-1][-1]['x']>2*u:clusters.append([])
                clusters[-1].append(r)
            for cluster in clusters:
                if len(cluster)<2:valid=False;break
                targets=[r for r in normal if .4*u<r['x']-cluster[-1]['x']<2*u and r['value']['up']==cluster[-1]['value']['up']]
                if not targets:valid=False;break
                target=min(targets,key=lambda r:r['x']);ids={r['head_id']for r in cluster}
                if not any(set(p['heads'])==ids for p in pairs)and not any(set(g['head_ids'])==ids for g in groups):valid=False;break
                for r in cluster:r['voice']=target['voice']
                smallgroups.append({'head_ids':[r['head_id']for r in cluster],'target_head_id':target['head_id'],'voice':target['voice']})
        if not valid:continue
        # A detected source numeral, not a count-derived guess, establishes
        # the measured tuplet ratio. Groups must have uniform source values.
        numbered=[]
        for group in groups:
            rr=[byhead[h]for h in group['head_ids']]
            if any(r['small']for r in rr)or len(rr)<3 or len({(r['type'],r['dots'])for r in rr})!=1:continue
            b=copy.deepcopy(group['beam']);mid=(b['x_start']+b['x_end'])/2;outer=(min if rr[0]['value']['up']else max)(group['proof']['actual_rails'],key=lambda rail:rail['slope']*mid+rail['intercept']);b.update(slope=outer['slope'],intercept=outer['intercept'],id=0,attack_count=len(b['attacks']))
            dd=[d for d in digits(gray,{'beams':[b],'unit':u})if d['classification'].get('accepted')]
            if not dd:continue
            if len(dd)!=1:valid=False;break
            num=dd[0]['classification']['value']
            if num!=len(b['attacks'])or num not in [3,5,6,7]:valid=False;break
            normal=2**(num.bit_length()-1)
            for r in rr:
                if r['ratio']is not None:valid=False;break
                r['ratio']=[num,normal]
            numbered.append({'head_ids':group['head_ids'],'ratio':[num,normal],'digit':dd[0]})
        if not valid or not numbered:continue
        # Read rests from the entire source span of each physical staff.
        found=[];source_tokens=[];measure=1
        for ti,t in enumerate(tt[0]):
            if 'barline'in t['rhythm']or 'repeat'in t['rhythm']:measure+=1
            elif measure==mi and t['rhythm'].startswith('rest')and t.get('image_coordinates'):source_tokens.append((ti,t))
        for staff in ['1','2']:
            rr=[r for r in rows if r['staff']==staff]
            if not rr:valid=False;break
            si={r['staff_index']for r in rr}
            if len(si)!=1:valid=False;break
            st=segmentation['staffs'][next(iter(si))];xmin=min(r['x']for r in rr)-.8*u;xmax=max(r['x']for r in rr)+.8*u;ys=staff_lines(st,(xmin+xmax)/2)
            candidates=rests(gray,[xmin,min(ys)-3*u,xmax,max(ys)+3*u],u)
            for rest in [v for v in candidates if v['accepted']]:
                x,y,w,h=rest['box'];cx=x+w/2
                matching=[(ti,t)for ti,t in source_tokens if('2'if t['position'].startswith('lower')else'1')==staff and abs(t['image_coordinates'][0]-cx)<1.5*u]
                if len(matching)!=1:valid=False;break
                ti,t=matching[0];up=not t['position'][-1:].isdigit();voices={r['voice']for r in rr if not r['small']and r['value']['up']==up}
                if len(voices)!=1:valid=False;break
                found.append({'rest':True,'x':cx,'staff':staff,'voice':next(iter(voices)),'type':rest['kind'],'dots':0,'ratio':None,'token_index':ti,'proof':rest})
        if not valid:continue
        # Unmatched decoder rests may be scheduler hallucinations only when
        # the attention slot is genuinely blank AND the complete physical
        # source streams independently leave no temporal gap for such a rest.
        rejectedrests=[]
        for ti,t in source_tokens:
            if any(r['token_index']==ti for r in found):continue
            x,y=t['image_coordinates'];xa,xb=round(x-.35*u),round(x+.35*u);ya,yb=round(y-.65*u),round(y+.65*u);patch=gray[max(0,ya):yb,max(0,xa):xb]
            fraction=float(np.mean(patch<140))if patch.size else 1
            if fraction>.01:valid=False;break
            rejectedrests.append({'token_index':ti,'source_slot':[xa,ya,xb,yb],'ink_fraction':fraction,'full_source_clock_also_required':True})
        if not valid:review.append({'measure':mi,'reason':'unmatched_decoder_rest_has_source_ink'});continue
        streams=collections.defaultdict(list)
        for r in rows:
            if not r['small']:streams[r['voice']].append(r)
        for r in found:streams[r['voice']].append(r)
        if any(len({r['value']['up']for r in rows if r['staff']==staff and not r['small']})!=2 for staff in ['1','2']):continue
        schedule=[]
        for voice,rr in streams.items():
            current=F(0)
            for r in sorted(rr,key=lambda r:r['x']):
                duration=WRITTEN[r['type']]*(F(3,2)if r['dots']else 1)*(F(r['ratio'][1],r['ratio'][0])if r['ratio']else 1);r.update(onset=str(current),duration=str(duration));schedule.append(r);current+=duration
            if current!=meter:valid=False;break
        if not valid:review.append({'measure':mi,'reason':'physical_voice_does_not_fill_meter','voice':voice,'source_total':str(current),'meter':str(meter)});continue
        for i,a in enumerate([r for r in rows if not r['small']]):
            if any(abs(a['x']-b['x'])<.4*u and a['onset']!=b['onset']for b in rows if not b['small']and b is not a):valid=False;break
        if not valid:review.append({'measure':mi,'reason':'source_simultaneous_columns_disagree'});continue
        for sg in smallgroups:
            target=byhead[sg['target_head_id']]
            for hid in sg['head_ids']:byhead[hid].update(onset=target['onset'],duration='0')
        proposals.append({'part':1,'measure':mi,'meter':str(meter),'notes':rows,'rests':found,'discarded_unproved_decoder_rests':rejectedrests,'source_beams':groups,'short_source_beams':pairs,'numbered_tuplets':numbered,'small_groups':smallgroups,'baseline_note_signature':[{k:n[k]for k in ['staff','voice','step','alter','octave','onset','duration','grace','chord']}for i,n in nn],'baseline_note_ordinals':[i for i,n in nn],'reference_used':False,'decoder_clock_used_for_schedule':False})
    return {'proposals':proposals,'review':review,'primary':str(primary),'source':str(image),'reference_used':False}

def apply(plan,candidate,output):
    root=ET.parse(candidate).getroot();notes=read_notes(root);changes=[];not_applied=[]
    accepted=[];bindings={}
    for p in plan['proposals']:
        nn=[n for n in notes if n['part']==p['part']and n['measure']==p['measure']];key=lambda d:json.dumps(d,sort_keys=True);bykey={}
        for n in nn:
            signature={k:n[k]for k in p['baseline_note_signature'][0]};bykey.setdefault(key(signature),[]).append(n)
        expected=collections.Counter(key(s)for s in p['baseline_note_signature']);actual=collections.Counter({k:len(v)for k,v in bykey.items()})
        current_sequence=[{k:n[k]for k in p['baseline_note_signature'][0]}for n in nn]
        voices={s['voice']for s in p['baseline_note_signature']}
        order_preserved=all([s for s in p['baseline_note_signature']if s['voice']==v]==[s for s in current_sequence if s['voice']==v]for v in voices)
        if expected!=actual or not order_preserved:not_applied.append({'measure':p['measure'],'reason':'current_candidate_identity_or_within_voice_order_changed'});continue
        bindings[p['measure']]={ordinal:bykey[key(sig)].pop(0)['node']for ordinal,sig in zip(p['baseline_note_ordinals'],p['baseline_note_signature'])};accepted.append(p)
    denominators=[F(r[k]).denominator for p in accepted for r in p['notes']+p['rests']for k in ['onset','duration']]
    if not accepted:Path(output).write_bytes(Path(candidate).read_bytes());return {'changes':[],'not_applied':not_applied,'reference_used':False}
    grid=math.lcm(*(int(x.text)for x in root.findall('part/measure/attributes/divisions')),*(denominators or[1]));div=1
    for m in root.findall('part/measure'):
        for c in m:
            if c.tag=='attributes'and c.findtext('divisions'):div=int(c.findtext('divisions'))
            for x in c.iter():
                if x.tag in ['duration','offset']and x.text:
                    d=F(x.text)*grid/div;assert d.denominator==1;x.text=str(int(d))
                elif x.tag=='divisions':x.text=str(grid)
    for p in accepted:
        m=root.findall('part')[p['part']-1].findall('measure')[p['measure']-1];original=bindings[p['measure']];streams=collections.defaultdict(list)
        byhead={r['head_id']:r for r in p['notes']};beam_marks=collections.defaultdict(dict);tuplet_marks={}
        for group in p['numbered_tuplets']:
            ids=sorted(group['head_ids'],key=lambda h:byhead[h]['x']);tuplet_marks[ids[0]]='start';tuplet_marks[ids[-1]]='stop'
        physical_groups=[g['head_ids']for g in p['source_beams']]+[g['heads']for g in p['short_source_beams']]
        for ids in sorted(physical_groups,key=lambda v:-len(v)):
            rr=sorted([byhead[h]for h in ids],key=lambda r:r['x'])
            for level in range(1,max(r['value']['beam_level']for r in rr)+1):
                runs=[]
                for r in rr:
                    if r['value']['beam_level']>=level:
                        if not runs or runs[-1][-1]is not rr[rr.index(r)-1]:runs.append([])
                        runs[-1].append(r)
                for run in runs:
                    for j,r in enumerate(run):
                        text=('backward hook'if r is rr[-1]else'forward hook')if len(run)==1 else'begin'if j==0 else'end'if j==len(run)-1 else'continue'
                        beam_marks[r['head_id']].setdefault(level,text)
        for r in p['notes']:
            node=copy.deepcopy(original[r['note_ordinal']])
            for tag in ['chord','grace','duration','type','dot','time-modification','beam','voice','stem']:
                for x in node.findall(tag):node.remove(x)
            for ns in node.findall('notations'):
                for x in ns.findall('tuplet'):ns.remove(x)
            if r['small']:ET.SubElement(node,'grace')
            else:ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid))
            ET.SubElement(node,'voice').text=r['voice'];ET.SubElement(node,'type').text=r['type']
            for i in range(r['dots']):ET.SubElement(node,'dot')
            if r['ratio']:
                tm=ET.SubElement(node,'time-modification');ET.SubElement(tm,'actual-notes').text=str(r['ratio'][0]);ET.SubElement(tm,'normal-notes').text=str(r['ratio'][1]);ET.SubElement(tm,'normal-type').text=r['type']
                if r['head_id']in tuplet_marks:
                    ns=node.find('notations')
                    if ns is None:ns=ET.SubElement(node,'notations')
                    ET.SubElement(ns,'tuplet',{'number':'1','type':tuplet_marks[r['head_id']],'bracket':'no','show-number':'actual'})
            ET.SubElement(node,'stem').text='up'if r['value']['up']else'down'
            for level,text in sorted(beam_marks[r['head_id']].items()):ET.SubElement(node,'beam',number=str(level)).text=text
            streams[r['voice']].append((F(r['onset']),r['x'],node,r))
        for r in p['rests']:
            node=ET.Element('note');ET.SubElement(node,'rest');ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=r['voice'];ET.SubElement(node,'type').text=r['type'];ET.SubElement(node,'staff').text=r['staff'];streams[r['voice']].append((F(r['onset']),r['x'],node,r))
        prefix=[c for c in m if c.tag not in ['note','backup','forward','barline']];tail=[c for c in m if c.tag=='barline'];children=prefix;last=F(0)
        for voice,rr in sorted(streams.items()):
            if last:
                bk=ET.Element('backup');ET.SubElement(bk,'duration').text=str(int(last*grid));children.append(bk)
            last=F(0)
            for onset,x,node,r in sorted(rr,key=lambda v:(v[0],v[1])):
                assert onset==last,'Complete physical source role must be contiguous'
                children.append(node)
                if not r.get('small',False):last+=F(r['duration'])
        children+=tail;m[:]=children;changes.append({'measure':p['measure'],'normal_source_notes':sum(not r['small']for r in p['notes']),'small_source_notes':sum(r['small']for r in p['notes']),'source_rest_count':len(p['rests']),'source_roles':[{'head_id':r['head_id'],'old_grace':r['was_grace'],'new_grace':r['small'],'onset':r['onset'],'duration':r['duration']}for r in p['notes']]})
    raw=Path(output).with_suffix('.source-raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,output);raw.unlink()
    return {'changes':changes,'not_applied':not_applied,'reference_used':False}
