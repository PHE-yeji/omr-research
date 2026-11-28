"""Export source-proved role clocks, retaining or explicitly accounting for nodes."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import cv2,numpy as np
from score_mapping import read_notes,align
from octave_lines import staff_lines

def identity(n):return tuple(n[k]for k in ['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave'])
def pitch(n):return n['step'],int(n['alter']),int(n['octave'])

def empty_model_head(gray,n,token,staff,u):
    if not token.get('image_coordinates'):return None
    x=token['image_coordinates'][0];ys=staff_lines(staff,x);sign,line,octave=n['clef'];bottom={'G':32,'F':24,'C':28}[sign]-2*(line-1)+7*octave;index=n['octave']*7+'CDEFGAB'.index(n['step']);y=ys[-1]-(index-bottom)*u/2
    xa,xb,ya,yb=round(x-.4*u),round(x+.4*u),round(y-.28*u),round(y+.28*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    patch=(gray[ya:yb,xa:xb]<140).astype('uint8');removed=[]
    for sy in ys:
        a=max(0,round(sy-.35*u));b=min(gray.shape[0],round(sy+.35*u)+1);lx=max(0,round(x-5*u));rx=min(gray.shape[1],round(x+5*u));profile=np.sum(gray[a:b,lx:rx]<110,axis=1)
        if not profile.size or profile.max()<6*u:return None
        hits=np.flatnonzero(profile>=profile.max()*.85)
        if hits[-1]-hits[0]>.3*u:return None
        actual=float(a+hits.mean());lo=max(0,round(actual-.12*u)-ya);hi=min(patch.shape[0],round(actual+.12*u)+1-ya)
        if hi>lo:patch[lo:hi]=0;removed.append(actual)
    ink=float(patch.mean())if patch.size else 1;radius=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max())
    if ink>.05 or radius>.12*u:return None
    return {'source_box':[xa,ya,xb-xa,yb-ya],'predicted_physical_pitch_center':[x,y],'remaining_ink_fraction':ink,'remaining_radius':radius,'actual_staff_rows_removed':removed,'source_complete_role_clock_also_required':True,'source_image_pixels_used':True}

def apply(p,candidate,image,tokens,output):
    changed=[r['path']for r in p.get('source_inputs',[])if hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()!=r['sha256']]
    if p.get('source_candidate_sha256')and hashlib.sha256(Path(candidate).read_bytes()).hexdigest()!=p['source_candidate_sha256']:changed.append(str(candidate))
    if changed:
        Path(output).write_bytes(Path(candidate).read_bytes());return {'changes':[],'withheld':[{'reason':'bound_source_or_candidate_changed','paths':changed}],'reference_used':False}
    root=ET.parse(candidate).getroot();original,_=align(ET.parse(p['primary']).getroot(),json.loads(Path(tokens).read_text()));current=read_notes(root);gray=cv2.imread(str(image),0);seg=p['source_geometry']['segmentation'];u=p['source_geometry']['beams']['unit'];accepted=[];withheld=[];already_correct=[]
    for pr in p['proposals']:
        nn=[n for n in current if n['part']==pr['part']and n['measure']==pr['measure']];rows=pr['source_notes'];bindings={};used=set();valid=True;recovered=[]
        fields=lambda r:(r['staff'],r['source_role'],r['onset'],r['duration'],r['step'],int(r['alter']),int(r['octave']),r['type'],r['dots'],None if not r['ratio']else tuple(r['ratio']))
        actual=lambda n:(n['staff'],n['voice'],n['onset'],n['duration'],n['step'],int(n['alter']),int(n['octave']),n['node'].findtext('type'),len(n['node'].findall('dot')),None if n['node'].find('time-modification')is None else(int(n['node'].findtext('time-modification/actual-notes')),int(n['node'].findtext('time-modification/normal-notes'))))
        if len(rows)==len(nn)and collections.Counter(map(fields,rows))==collections.Counter(map(actual,nn))and not any(n['grace']or n['chord']for n in nn)and root.findall('part')[pr['part']-1].findall('measure')[pr['measure']-1].find('attributes/time/senza-misura')is None:already_correct.append(pr['measure']);continue
        # A previous source pass can have changed the numerical clock while
        # preserving an entire logical voice's ordered pitch/role sequence.
        # Certify that whole sequence before using its ordinal provenance.
        provenance={};reverse_provenance={}
        contexts={(n['staff'],n['voice'])for n in nn}
        for staff,voice in contexts:
            old=[(i,n)for i,n in enumerate(original)if n['part']==pr['part']and n['measure']==pr['measure']and n['staff']==staff and n['voice']==voice];new=[n for n in nn if n['staff']==staff and n['voice']==voice]
            key=lambda n:(pitch(n),n['grace'],n['chord'],n['node'].findtext('type'),len(n['node'].findall('dot')))
            if len(old)==len(new)and [key(n)for i,n in old]==[key(n)for n in new]:
                for (i,n),actual in zip(old,new):provenance[i]=actual['node'];reverse_provenance[id(actual['node'])]=n
        # Exact owning-baseline matches retain every existing expression.
        for r in rows:
            if r['ordinal']is None:continue
            old=original[r['ordinal']];matches=[n for n in nn if identity(n)==identity(old)]
            node=matches[0]['node']if len(matches)==1 else provenance.get(r['ordinal'])
            if node is not None and id(node)not in used:bindings[r['head_id']]=copy.deepcopy(node);used.add(id(node))
        # Earlier source reconstruction may already own all beam pitches
        # while collapsing separate logical voices. Only an exact ordered
        # physical pitch sequence can bind the remaining complete stream.
        for staff in ['1','2']:
            target=sorted([r for g in pr['groups']if g.get('proof')for r in g['rows']if r['staff']==staff and r['head_id']not in bindings],key=lambda r:F(r['onset']));available=sorted([n for n in nn if n['staff']==staff and id(n['node'])not in used and n['node'].findtext('type')!='quarter'],key=lambda n:F(n['onset']))
            if len(target)==len(available)and [pitch(r)for r in target]==[pitch(n)for n in available]:
                for r,n in zip(target,available):bindings[r['head_id']]=copy.deepcopy(n['node']);used.add(id(n['node']))
        # Genuine source roles missing from the current reconstruction retain
        # the original role's expression when exact provenance is available.
        for r in rows:
            if r['head_id']in bindings:continue
            node=copy.deepcopy(original[r['ordinal']]['node'])if r['ordinal']is not None else ET.Element('note')
            bindings[r['head_id']]=node;recovered.append({'head_id':r['head_id'],'original_ordinal':r['ordinal'],'source_value':r['type'],'pitch':pitch(r)})
        extras=[];transfers=[]
        for n in nn:
            if id(n['node'])in used:continue
            old=[z for z in original if identity(z)==identity(n)]
            if not old and id(n['node'])in reverse_provenance:old=[reverse_provenance[id(n['node'])]]
            if len(old)!=1:valid=False;withheld.append({'measure':pr['measure'],'reason':'unbound_current_note_has_no_unique_baseline_provenance','current_identity':list(identity(n))});break
            old=old[0];token=old['token'];same=[r for r in rows if r['staff']==n['staff']and pitch(r)==pitch(n)and token.get('image_coordinates')and abs(token['image_coordinates'][0]-r['x'])<.8*u];expressions=[e for ns in n['node'].findall('notations')for e in ns if e.tag!='tuplet'];other=[e.tag for e in n['node']if e.tag not in ['pitch','duration','voice','type','dot','time-modification','stem','staff','beam','notations']]
            if other:valid=False;withheld.append({'measure':pr['measure'],'reason':'unbound_current_note_has_protected_children','children':other});break
            if len(same)==1 and all(e.tag=='slur'and e.get('type')=='stop'for e in expressions):
                target=bindings[same[0]['head_id']]
                ns=target.find('notations')
                if ns is None:ns=ET.SubElement(target,'notations')
                for e in expressions:
                    if not any(ET.tostring(e)==ET.tostring(q)for q in ns):ns.append(copy.deepcopy(e))
                transfers.append({'duplicate_pitch':pitch(n),'source_head':same[0]['head_id'],'source_attention_x':token['image_coordinates'][0],'slur_stops_moved_to_actual_source_attack':len(expressions)});continue
            choices=[r for r in rows if r['staff']==n['staff']]
            if not choices:valid=False;break
            proof=empty_model_head(gray,old,token,seg['staffs'][choices[0]['staff_index']],u)
            if expressions or proof is None:valid=False;withheld.append({'measure':pr['measure'],'reason':'unbound_model_note_has_ink_or_unresolved_expression','pitch':pitch(n),'expressions':[e.tag for e in expressions]});break
            extras.append({'baseline_token_index':token['token_index'],'pitch':pitch(n),'source_absence_evidence':proof})
        if not valid:continue
        # No readable additional physical role may hide outside the accepted
        # complete beam/held inventory within these source staff spans.
        source_ids={r['head_id']for r in rows};orphans=[]
        from source_polyphonic_clock import read_value
        for staff in ['1','2']:
            rr=[r for r in rows if r['staff']==staff];si=rr[0]['staff_index'];xmin=min(r['x']for r in rr)-.5*u;xmax=max(r['x']for r in rr)+.5*u
            for hi,h in enumerate(seg['heads']):
                x,y=h['center']
                if hi in source_ids or not xmin<x<xmax:continue
                nearest=min(range(len(seg['staffs'])),key=lambda k:abs(np.mean(staff_lines(seg['staffs'][k],x))-y))
                if nearest!=si:continue
                vp=read_value(gray,h,seg['staffs'][si],u)
                if vp is not None:orphans.append(hi)
        if orphans:withheld.append({'measure':pr['measure'],'reason':'additional_unrecognized_physical_roles','heads':orphans});continue
        m=root.findall('part')[pr['part']-1].findall('measure')[pr['measure']-1]
        if m.findall('note/rest')or any(c.tag not in ['note','backup','forward','attributes','print','barline']for c in m):withheld.append({'measure':pr['measure'],'reason':'context_or_rest_requires_separate_source_attachment'});continue
        measured_time=None
        if m.find('attributes/time/senza-misura')is not None:
            # The source plan already proved actual printed tuplet counts
            # and a complete independent ordinary role. A previous free
            # reconstruction marker must not override that measured evidence.
            # Keep the existing primary numerical convention; full-PDF source
            # meter inheritance remains a separate, explicitly inferred step.
            source_part=ET.parse(p['primary']).getroot().findall('part')[pr['part']-1]
            numerical=[t for mm in source_part.findall('measure')[:pr['measure']]for t in mm.findall('attributes/time')if str(t.findtext('beats')).isdigit()and str(t.findtext('beat-type')).isdigit()]
            if not numerical or F(int(numerical[-1].findtext('beats'))*4,int(numerical[-1].findtext('beat-type')))!=F(pr['meter']):
                withheld.append({'measure':pr['measure'],'reason':'no_matching_existing_numeric_source_context_for_measured_role'});continue
            measured_time=[numerical[-1].findtext('beats'),numerical[-1].findtext('beat-type')]
        accepted.append((pr,bindings,extras,transfers,recovered,measured_time))
    if not accepted:Path(output).write_bytes(Path(candidate).read_bytes());return {'changes':[],'withheld':withheld,'already_correct_measures':already_correct,'reference_used':False}
    grid=math.lcm(*(int(x.text)for x in root.findall('part/measure/attributes/divisions')),*(F(r[k]).denominator for pr,*_ in accepted for r in pr['source_notes']for k in ['onset','duration']));div=1
    for m in root.findall('part/measure'):
        if m.findtext('attributes/divisions'):div=int(m.findtext('attributes/divisions'))
        for e in m.iter():
            if e.tag in ['duration','offset']and e.text:
                value=F(e.text)*grid/div;assert value.denominator==1;e.text=str(int(value))
            elif e.tag=='divisions':e.text=str(grid)
    changes=[];order={tag:i for i,tag in enumerate(['grace','cue','chord','pitch','unpitched','rest','duration','tie','instrument','footnote','level','voice','type','dot','accidental','time-modification','stem','notehead','notehead-text','staff','beam','notations','lyric','play','listen'])}
    for pr,bindings,extras,transfers,recovered,measured_time in accepted:
        m=root.findall('part')[pr['part']-1].findall('measure')[pr['measure']-1];children=[c for c in m if c.tag in ['attributes','print']];tail=m.findall('barline');streams=collections.defaultdict(list)
        for g in pr['groups']:
            for j,r in enumerate(g['rows']):
                node=copy.deepcopy(bindings[r['head_id']]);oldpitch=node.find('pitch')
                if oldpitch is None:oldpitch=ET.SubElement(node,'pitch')
                target={'step':r['step'],'alter':str(r['alter']),'octave':str(r['octave'])}
                for tag,value in target.items():
                    e=oldpitch.find(tag)
                    if e is None:e=ET.SubElement(oldpitch,tag)
                    e.text=value
                oldpitch[:]=sorted(oldpitch,key=lambda e:['step','alter','octave'].index(e.tag))
                for tag in ['chord','grace','duration','voice','type','dot','time-modification','stem','staff','beam']:
                    for e in node.findall(tag):node.remove(e)
                for ns in node.findall('notations'):
                    for e in ns.findall('tuplet'):ns.remove(e)
                ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=r['source_role'];ET.SubElement(node,'type').text=r['type']
                for k in range(r['dots']):ET.SubElement(node,'dot')
                if r['ratio']:
                    tm=ET.SubElement(node,'time-modification');ET.SubElement(tm,'actual-notes').text=str(r['ratio'][0]);ET.SubElement(tm,'normal-notes').text=str(r['ratio'][1]);ET.SubElement(tm,'normal-type').text=r['type']
                    if j in [0,len(g['rows'])-1]:
                        ns=node.find('notations')
                        if ns is None:ns=ET.SubElement(node,'notations')
                        ET.SubElement(ns,'tuplet',{'number':'1','type':'start'if j==0 else'stop','bracket':'no','show-number':'actual'})
                ET.SubElement(node,'stem').text='up'if r['value']['up']else'down';ET.SubElement(node,'staff').text=r['staff']
                if g.get('proof'):
                    for level in range(1,g['proof']['count']+1):ET.SubElement(node,'beam',number=str(level)).text='begin'if j==0 else'end'if j==len(g['rows'])-1 else'continue'
                node[:]=sorted(node,key=lambda e:order.get(e.tag,999));streams[(r['staff'],r['source_role'])].append((F(r['onset']),node,F(r['duration'])))
        cursor=F(0)
        for ctx,rr in sorted(streams.items()):
            if cursor:bk=ET.Element('backup');ET.SubElement(bk,'duration').text=str(int(cursor*grid));children.append(bk)
            cursor=F(0)
            for onset,node,duration in sorted(rr,key=lambda r:r[0]):assert onset==cursor;children.append(node);cursor+=duration
        if measured_time:
            for attrs in [c for c in children if c.tag=='attributes']:
                for time in attrs.findall('time'):
                    if time.find('senza-misura')is not None:
                        time[:]=[];ET.SubElement(time,'beats').text=measured_time[0];ET.SubElement(time,'beat-type').text=measured_time[1]
        children+=tail;m[:]=children;changes.append({'measure':pr['measure'],'restored_measured_numeric_time':measured_time,'source_roles':len(pr['source_notes']),'source_numbered_ratios':[g['ratio']for g in pr['groups']if g['ratio']],'removed_empty_model_roles':extras,'merged_duplicate_source_roles':transfers,'restored_current_missing_source_roles':recovered})
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);return {'changes':changes,'withheld':withheld,'already_correct_measures':already_correct,'reference_used':False,'automatic_publication_approved':False}

