"""Recover omitted members of complete source-proved existing grace groups."""
import collections,copy,hashlib,itertools,json
from pathlib import Path
import xml.etree.ElementTree as ET
import cv2,numpy as np
from score_mapping import align
from source_temporal_notes import read as notes_read
from source_small_clef_context import build as clefs,at
from source_small_beam_group import read as source_group
from source_complete_header_key import read as header_key
from source_legacy_header_key import read as established_header_key
from source_grace_accidental_lane import read as lane
from source_quantized_clock import physical_bars
from source_consensus_staff_shapes import read as shapes
from source_consensus_ruler_pitch import read as pitch
from octave_lines import staff_lines
from normalize_musicxml import key_alter
from tuplet_digits import detect as printed_digits

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def sig(n):return tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),)
def runs(notes):
    streams=collections.defaultdict(list)
    for i,n in enumerate(notes):streams[n['part'],n['measure'],n['staff'],n['voice']].append((i,n))
    out=[]
    for key,stream in streams.items():
        pending=[]
        for i,n in stream:
            if n['grace']:pending.append((i,n));continue
            if pending:out.append((pending,(i,n)));pending=[]
    return out

def plan(image,primary,tokens,segmentation,beam_graph,candidate):
    inputs={k:Path(v).resolve()for k,v in dict(image=image,primary=primary,tokens=tokens,segmentation=segmentation,beam_graph=beam_graph).items()};candidate=Path(candidate).resolve();proposals=[];review=[]
    def result():return {'proposals':proposals,'review':review,'inference_inputs':{k:str(v)for k,v in inputs.items()},'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs.values()],'candidate':str(candidate),'candidate_sha256':sha(candidate),'reference_used':False,'fixed_performance_duration_or_tuplet_claimed':False}
    g=cv2.imread(str(inputs['image']),0);seg=load(inputs['segmentation']);beams=load(inputs['beam_graph']);u=beams['unit'];tt=load(inputs['tokens']);base,reject=align(ET.parse(inputs['primary']).getroot(),tt);root=ET.parse(candidate).getroot()
    if reject or len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return result()
    try:current=notes_read(root)
    except ValueError:return result()
    cruns=runs(current);context=None;keycache={};owners=set()
    for oldgrace,(principal_i,principal)in runs(base):
        if len(oldgrace)<2 or principal['chord']or any(n['chord']or n['node'].find('time-modification')is not None or n['node'].find('tie')is not None for i,n in oldgrace):continue
        oldseq=[sig(n)for i,n in oldgrace];matches=[(rr,pp)for rr,pp in cruns if sig(pp[1])==sig(principal)and[ sig(n)for i,n in rr]==oldseq]
        if len(matches)!=1:continue
        nowgrace,nowprincipal=matches[0];points=[n['token'].get('image_coordinates')for i,n in oldgrace];endpt=principal['token'].get('image_coordinates')
        if any(p is None for p in points)or endpt is None:continue
        sis=[j for j in range(len(seg['staffs']))if j%2==int(principal['staff'])-1];si=min(sis,key=lambda j:abs(np.mean(staff_lines(seg['staffs'][j],endpt[0]))-endpt[1]));staff=seg['staffs'][si];options=[]
        for beam in beams['beams']:
            if not len(oldgrace)<beam['attack_count']<=len(oldgrace)+4:continue
            if any(a.get('physical_beam_count')!=1 for a in beam['attacks']):continue
            centers=[seg['heads'][h]['center']for a in beam['attacks']for h in a['head_ids']]
            if not centers or not max(x for x,y in centers)<endpt[0]+u or abs(max(x for x,y in centers)-endpt[0])>4*u:continue
            if max(abs(min(centers,key=lambda c:abs(c[0]-p[0]))[1]-p[1])for p in points)>5*u:continue
            if min(p[0]for p in points)<min(x for x,y in centers)-2*u or max(p[0]for p in points)>max(x for x,y in centers)+2*u:continue
            if context is None:context=clefs(g,seg,tt)
            cp=at(context,si,min(x for x,y in centers))
            if cp is None or tuple(cp[0])!=tuple(principal['clef']or()):continue
            proof=source_group(g,seg,beam,u,si,cp[0])
            if not proof['accepted']:continue
            rail=proof['actual_rail'];digitbeam=dict(beam,x_start=rail['x_start'],x_end=rail['x_end'],slope=rail['slope'],intercept=rail['intercept']);digits=printed_digits(inputs['image'],{'unit':u,'beams':[digitbeam]})
            if any(q['classification']['accepted']for q in digits):review.append({'measure':principal['measure'],'reason':'printed_numeral_conflicts_with_free_grace_recovery'});continue
            proof['printed_digit_candidates']=digits
            rows=proof['rows'];geometry=[('CDEFGAB'[r['pitch']['index']%7],r['pitch']['index']//7)for r in rows];mappings=[]
            for combo in itertools.combinations(range(len(rows)),len(oldgrace)):
                if all(geometry[j]==(n['step'],n['octave'])and abs(rows[j]['head']['center'][0]-p[0])<2*u and abs(rows[j]['head']['center'][1]-p[1])<5*u for j,(i,n),p in zip(combo,oldgrace,points)):mappings.append(combo)
            if len(mappings)!=1:continue
            # The following principal must be a uniquely located normal source head.
            principal_heads=[]
            for hi,h in enumerate(seg['heads']):
                x,y=h['center']
                if not .4*u<x-rows[-1]['head']['center'][0]<4*u or abs(x-endpt[0])>1.5*u or abs(y-endpt[1])>4*u:continue
                fits=[f for f in shapes(g,h,staff,u)if f['accepted']and np.hypot(*(np.array(f['center'])-h['center']))<.35*u]
                if len(fits)!=1:continue
                f=fits[0];pp=pitch(g,{'center':f['center'],'size':f['size']},staff,cp[0],u,f)
                if pp and('CDEFGAB'[pp['index']%7],pp['index']//7)==(principal['step'],principal['octave']):principal_heads.append({'id':hi,'shape':f,'pitch':pp})
            if len(principal_heads)!=1:continue
            options.append({'beam':beam,'proof':proof,'mapping':mappings[0],'clef':cp,'principal_head':principal_heads[0]})
        if len(options)!=1:continue
        option=options[0];proof=option['proof'];rows=proof['rows'];leftx=rows[0]['head']['center'][0];rightx=option['principal_head']['shape']['center'][0];bars=physical_bars(g,seg['staffs'][si//2*2],seg['staffs'][si//2*2+1],leftx,u);lb=[b for b in bars if b['x']<leftx-u];rb=[b for b in bars if b['x']>rightx+.5*u]
        if not lb or not rb:continue
        left=max(lb,key=lambda q:q['x']);right=min(rb,key=lambda q:q['x']);barinside=[b for b in bars if leftx+.5*u<b['x']<rightx-.5*u]
        if barinside:continue
        if si not in keycache:
            keys=[]
            for ksi in [si//2*2,si//2*2+1]:
                ks=seg['staffs'][ksi];start=min(p['source_lines'][0][0]for p in ks['points']);headers=[c for c in context['by_staff'][ksi]if c['accepted']and c['source_x']<start+6*u];reader=header_key if ksi==si else established_header_key;keys.append(reader(g,ks,headers[0],seg['heads'],u)if len(headers)==1 else None)
            keycache[si]=dict(keys[si%2],independent_paired_staff_key=keys[1-si%2])if all(k is not None for k in keys)and keys[0]['fifths']==keys[1]['fifths']else None
        key=keycache[si]
        if key is None:review.append({'measure':principal['measure'],'reason':'whole_header_key_unproved'});continue
        active=[k.findtext('fifths')for mm in root.findall('part/measure')[:principal['measure']]for k in mm.findall('attributes/key')if k.get('number',principal['staff'])==principal['staff']]
        if not active or int(active[-1])!=key['fifths']:review.append({'measure':principal['measure'],'reason':'source_key_conflicts_with_current_context'});continue
        mapped=set(option['mapping']);insertions=[];valid=True
        for j,r in enumerate(rows):
            if j in mapped:continue
            proof_lane=lane(g,seg,si,r,proof,left['x'],u)
            if proof_lane is None or not proof_lane['accepted']:valid=False;review.append({'measure':principal['measure'],'reason':'missing_grace_accidental_lane_has_unowned_ink'});break
            idx=r['pitch']['index'];step='CDEFGAB'[idx%7];octave=idx//7;alter=key_alter(step,key['fifths']);nextmapped=next((i for i,k in enumerate(option['mapping'])if k>j),None);before_ordinal=nowgrace[nextmapped][0]if nextmapped is not None else nowprincipal[0];source_id='source-grace-'+hashlib.sha256((sha(inputs['image'])+':'+str(si)+':'+repr(r['head']['center'])).encode()).hexdigest()[:20]
            insertions.append({'row_index':j,'head_id':r['head_id'],'pitch':[step,alter,octave],'before_ordinal':before_ordinal,'staff':principal['staff'],'voice':principal['voice'],'measure':principal['measure'],'onset':principal['onset'],'xml_id':source_id,'source_accidental_lane':proof_lane})
        identity=(si,option['beam']['id'])
        if not valid or not insertions or identity in owners:continue
        owners.add(identity);proposals.append({'measure':principal['measure'],'staff_index':si,'beam_id':option['beam']['id'],'source_group':proof,'source_clef':option['clef'],'source_key':key,'source_bar_bounds':[left,right],'principal_source_head':option['principal_head'],'existing_grace_ordinals':[i for i,n in nowgrace],'principal_ordinal':nowprincipal[0],'source_mapping':list(option['mapping']),'insertions':insertions,'reference_used':False,'no_fixed_duration_or_tuplet':True})
    return result()

def apply(p,candidate,output):
    candidate=Path(candidate);output=Path(output)
    if sha(candidate)!=p['candidate_sha256']or any(sha(q['path'])!=q['sha256']for q in p['source_inputs']):raise ValueError('Changed candidate or source')
    fresh=plan(**{k:Path(v)for k,v in p['inference_inputs'].items()},candidate=candidate)
    if json.loads(json.dumps(fresh))!=json.loads(json.dumps(p)):raise ValueError('Grace proposal does not reproduce from source')
    if not p['proposals']:output.write_bytes(candidate.read_bytes());return {'changes':[],'exact_reverse_xml_restored':True,'source_replanned':True}
    root=ET.parse(candidate).getroot();before=ET.tostring(root);notes=notes_read(root);oldids={n.get('id')for n in root.iter('note')};added=[];changes=[]
    for proposal in p['proposals']:
        for ins in proposal['insertions']:
            if ins['xml_id']in oldids:raise ValueError('Existing source grace ID collision')
            anchor=notes[ins['before_ordinal']]['node'];parent=next(m for m in root.findall('part/measure')if anchor in list(m));n=ET.Element('note',id=ins['xml_id']);ET.SubElement(n,'grace');pp=ET.SubElement(n,'pitch');step,alter,octave=ins['pitch'];ET.SubElement(pp,'step').text=step
            if alter:ET.SubElement(pp,'alter').text=str(alter)
            ET.SubElement(pp,'octave').text=str(octave);ET.SubElement(n,'voice').text=ins['voice'];ET.SubElement(n,'type').text='eighth';ET.SubElement(n,'stem').text=proposal['source_group']['rows'][ins['row_index']]['stem']['direction'];ET.SubElement(n,'staff').text=ins['staff'];parent.insert(list(parent).index(anchor),n);added.append((parent,n));oldids.add(ins['xml_id']);changes.append({k:ins[k]for k in ['measure','pitch','xml_id','before_ordinal']})
    after=notes_read(root);assert len(after)==len(notes)+len(added);original=[q for q in after if not q['node'].get('id','').startswith('source-grace-')];existing=[q for q in notes if not q['node'].get('id','').startswith('source-grace-')];assert len(original)==len(existing)and all(sig(x)==sig(y)for x,y in zip(original,existing));saved=ET.tostring(root)
    for parent,n in added:parent.remove(n)
    if ET.tostring(root)!=before:raise ValueError('Original XML altered by grace insertion')
    root=ET.fromstring(saved);output.parent.mkdir(parents=True,exist_ok=True);ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);return {'changes':changes,'source_replanned':True,'exact_reverse_xml_restored':True,'existing_note_clock_and_XML_unchanged':True,'no_fixed_duration_or_tuplet':True,'reference_used':False}
