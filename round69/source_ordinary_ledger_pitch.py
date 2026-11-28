"""Independent source binding for ordinary ledger-note pitch disagreements.

No evaluation reference, score name, bar number, desired pitch or count enters
recognition. Complete existing columns are rebound without predicted pitch.
"""
import collections,copy,hashlib,json
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
from scipy.optimize import linear_sum_assignment
from score_mapping import align
from source_temporal_notes import read
from source_small_clef_context import build as clefs,at
from source_complete_ledger_columns import candidates,complete
from source_legacy_header_key import read as key_read
from source_owned_accidental_exclusion import read as exclude_sign
from source_legacy_glyph_ownership import read as signs
from source_quantized_clock import physical_bars
from octave_lines import staff_lines
from normalize_musicxml import key_alter

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']

def groups(notes):
    out=[]
    for i,n in enumerate(notes):
        if not n['chord']:out.append([])
        if not out:raise ValueError('Orphan existing chord')
        out[-1].append((i,n))
    return out

def signature(group):
    return tuple(tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),len(n['node'].findall('dot')))for i,n in group)

def prior_blank(gray,head,staff,left,u,shape):
    x,y=head['center'];xa,xb=round(left+.25*u),round(x-.85*u);ya,yb=round(y-.4*u),round(y+.4*u)+1
    if xa>=xb or min(xa,ya)<0 or yb>gray.shape[0]:return None
    ink=(gray[ya:yb,xa:xb]<140).astype('uint8')
    # Only narrow independently measured horizontal lattice rows are excluded.
    for line in shape['actual_line_proofs']['lines']:
        a,b=max(0,round(line-.12*u)-ya),min(ink.shape[0],round(line+.12*u)+1-ya)
        if b>a:ink[a:b]=0
    _,_,stats,_=cv2.connectedComponentsWithStats(ink);unowned=[list(map(int,q))for q in stats[1:]if q[4]>2]
    return {'accepted':not unowned,'source_box':[xa,ya,xb-xa,yb-ya],'unowned_components':unowned,'actual_ink_not_inferred_from_decoder':True,'reference_used':False}

def plan(image,primary,tokens,segmentation,beam_graph,candidate):
    inputs={k:Path(v).resolve()for k,v in dict(image=image,primary=primary,tokens=tokens,segmentation=segmentation,beam_graph=beam_graph).items()};candidate=Path(candidate).resolve();proposals=[];review=[]
    def result():return {'proposals':proposals,'review':review,'inference_inputs':{k:str(v)for k,v in inputs.items()},'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs.values()],'candidate':str(candidate),'candidate_sha256':sha(candidate),'reference_used':False,'predicted_pitch_used_for_source_binding':False,'changes_clock_or_note_inventory':False}
    g=cv2.imread(str(inputs['image']),0);seg=load(inputs['segmentation']);u=load(inputs['beam_graph'])['unit'];tt=load(inputs['tokens']);base,reject=align(ET.parse(inputs['primary']).getroot(),tt);root=ET.parse(candidate).getroot()
    if reject or len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return result()
    try:now=read(root);bg=groups(base);ng=groups(now)
    except ValueError:return result()
    current=collections.defaultdict(list)
    for group in ng:current[signature(group)].append(group)
    context=clefs(g,seg,tt);fitcache={};keycache={};barcache={};bindings=[];owners=collections.defaultdict(list)
    def physical(n):
        pt=n['token'].get('image_coordinates')
        if pt is None:return None
        ss=[si for si in range(len(seg['staffs']))if si%2==int(n['staff'])-1]
        return min(ss,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],pt[0]))-pt[1]))if ss else None
    for group in bg:
        gi=group[0][0];n=group[0][1];target=current.get(signature(group),[])
        if len(target)!=1 or any(q['grace']or q['node'].find('time-modification')is not None or q['node'].find('tie')is not None or q['node'].find('notations/tied')is not None for _,q in group+target[0]):continue
        if any(q['node'].findtext('type')not in ['quarter','half']for _,q in group):continue
        points=[q['token'].get('image_coordinates')for _,q in group]
        if any(p is None for p in points):continue
        sis={physical(q)for _,q in group}
        if len(sis)!=1 or None in sis:continue
        si=next(iter(sis));staff=seg['staffs'][si];x=float(np.mean([p[0]for p in points]));ys=staff_lines(staff,x)
        if max(p[0]for p in points)-min(p[0]for p in points)>u or not any(p[1]<ys[0]-1.3*u or p[1]>ys[-1]+1.3*u for p in points):continue
        cp=at(context,si,x)
        if cp is None or any(tuple(q['clef']or())!=tuple(cp[0])for _,q in group+target[0]):continue
        ranked=[]
        for rows in candidates(g,seg,si,points,u,cp[0],fitcache):
            if len(rows)!=len(group):continue
            matrix=np.array([[((r['head']['center'][0]-p[0])/u)**2+.2*((r['head']['center'][1]-p[1])/u)**2 for r in rows]for p in points]);ri,ci=linear_sum_assignment(matrix);score=float(matrix[ri,ci].sum());margins=[]
            if any(abs(rows[j]['head']['center'][0]-points[i][0])>1.5*u or abs(rows[j]['head']['center'][1]-points[i][1])>3*u for i,j in zip(ri,ci)):continue
            for i,j in zip(ri,ci):
                cost=matrix[i,j];matrix[i,j]=1e6;ar,ac=linear_sum_assignment(matrix);margins.append(float(matrix[ar,ac].sum()-score));matrix[i,j]=cost
            if min(margins)<.5:continue
            proof=complete(g,rows,staff,u)
            if not proof['accepted']:continue
            ordered=[rows[int(j)]for j in ci]
            if any(r['value']['type']!=q['node'].findtext('type')or r['value']['dots']!=len(q['node'].findall('dot'))for r,(_,q)in zip(ordered,group)):continue
            ranked.append((score,ordered,proof,margins))
        ranked.sort(key=lambda q:q[0])
        if not ranked or len(ranked)>1 and ranked[1][0]-ranked[0][0]<.75:continue
        cost,rows,proof,margins=ranked[0];owner=(si,round(proof['shared_stem']['x'],1),round(proof['shared_stem']['free_y'],1),proof['shared_stem']['direction']);owners[owner].append(gi);bindings.append({'group':group,'current':target[0],'staff_index':si,'clef':cp,'rows':rows,'proof':proof,'owner':owner,'binding_cost':cost,'binding_margins':margins})
    for b in bindings:
        group=b['group'];n=group[0][1];gi=group[0][0];rows=b['rows'];si=b['staff_index'];staff=seg['staffs'][si];x=float(np.mean([r['head']['center'][0]for r in rows]));different=[j for j,(r,(_,q))in enumerate(zip(rows,group))if(r['geometry']['index']//7,'CDEFGAB'[r['geometry']['index']%7])!=(q['octave'],q['step'])]
        if not different:continue
        why=lambda reason:review.append({'group_root':gi,'measure':n['measure'],'reason':reason})
        if len(owners[b['owner']])!=1:why('physical_source_column_has_multiple_model_owners');continue
        if si not in barcache:barcache[si]=physical_bars(g,seg['staffs'][si//2*2],seg['staffs'][si//2*2+1],x,u)
        bars=barcache[si];lb=[q for q in bars if q['x']<x-.5*u];rb=[q for q in bars if q['x']>x+.5*u]
        if not lb or not rb:why('both_physical_bar_boundaries_not_proved');continue
        left=max(lb,key=lambda q:q['x']);right=min(rb,key=lambda q:q['x']);peers=[(i,q)for gg in bg for i,q in gg if q['measure']==n['measure']and physical(q)==si]
        if any(not left['x']-.3*u<q['token']['image_coordinates'][0]<right['x']+.3*u for _,q in peers):why('logical_measure_spans_multiple_source_bars');continue
        # Independent source reading order may not reverse adjacent same-voice attacks.
        neighbours=[gg for gg in bg if gg[0][1]['measure']==n['measure']and gg[0][1]['staff']==n['staff']and gg[0][1]['voice']==n['voice']and physical(gg[0][1])==si]
        pos=next(i for i,gg in enumerate(neighbours)if gg[0][0]==gi);prev=neighbours[pos-1]if pos else None;after=neighbours[pos+1]if pos+1<len(neighbours)else None
        if prev and x<np.mean([q['token']['image_coordinates'][0]for _,q in prev])-.5*u or after and x>np.mean([q['token']['image_coordinates'][0]for _,q in after])+.5*u:why('source_reading_order_conflict');continue
        if si not in keycache:
            start=min(p['source_lines'][0][0]for p in staff['points']);headers=[q for q in context['by_staff'][si]if q['accepted']and q['source_x']<start+6*u];keycache[si]=key_read(g,staff,headers[0],seg['heads'],u)if len(headers)==1 else None
        key=keycache[si]
        if key is None or not key['accepted']:why('independent_header_key_unproved');continue
        attacks=[{'measure':n['measure'],'heads':[{'head_id':r['id'],'center':r['head']['center'],'staff':n['staff']}for r in rows]}];explicit=signs(g,attacks,u,{r['id']:left['x']for r in rows});changes=[];valid=True
        for j in different:
            r=rows[j];old=b['current'][j][1];index=r['geometry']['index'];step='CDEFGAB'[index%7];octave=index//7;sign=explicit.get(r['id']);absent=prior=None
            if sign is not None:
                if sign.get('cancellation_prefix_glyphs'):valid=False;break
                alter=sign['alter']
            else:
                absent=exclude_sign(g,r['head'],staff,u,left['x'],owned_rows=rows);prior=prior_blank(g,r['head'],staff,left['x'],u,r['shape'])
                if absent is None or not absent['accepted']or prior is None or not prior['accepted']:valid=False;break
                alter=key_alter(step,key['fifths'])
            changes.append({'ordinal':b['current'][j][0],'source_ordinal':group[j][0],'before':{k:old[k]for k in FIELDS},'after_pitch':[step,alter,octave],'source_row':r,'explicit_sign':sign,'all_current_sign_classes_excluded':absent,'no_prior_same_pitch_source_ink':prior})
        if not valid:why('new_pitch_accidental_or_carry_not_proved');continue
        proposals.append({'measure':n['measure'],'group_root':gi,'staff_index':si,'source_rows':rows,'source_clef':b['clef'],'source_key':key,'source_bar_bounds':[left,right],'complete_column_proof':b['proof'],'source_binding_cost':b['binding_cost'],'alternative_assignment_margins':b['binding_margins'],'existing_group_ordinals':[i for i,q in b['current']],'changes':changes,'reference_used':False})
    return result()


def apply(p,candidate,output):
    candidate=Path(candidate);output=Path(output)
    if sha(candidate)!=p['candidate_sha256']or any(sha(q['path'])!=q['sha256']for q in p['source_inputs']):raise ValueError('Changed candidate or source')
    fresh=plan(**{k:Path(v)for k,v in p['inference_inputs'].items()},candidate=candidate)
    if json.loads(json.dumps(fresh))!=json.loads(json.dumps(p)):raise ValueError('Source pitch proposal no longer reproduces')
    if not p['proposals']:output.write_bytes(candidate.read_bytes());return {'changes':[],'source_replanned':True,'note_inventory_and_clock_unchanged':True}
    root=ET.parse(candidate).getroot();before=ET.tostring(root);notes=read(root);original_nodes={};changes=[]
    for proposal in p['proposals']:
        for c in proposal['changes']:
            ordinal=c['ordinal'];n=notes[ordinal]
            if ordinal in original_nodes or any(n[k]!=c['before'][k]for k in FIELDS):raise ValueError('Nonunique existing note identity')
            node=n['node'];original_nodes[ordinal]=copy.deepcopy(node);step,alter,octave=c['after_pitch'];pitch_node=node.find('pitch');pitch_node.find('step').text=step;pitch_node.find('octave').text=str(octave)
            for child in pitch_node.findall('alter'):pitch_node.remove(child)
            if alter:cc=ET.Element('alter');cc.text=str(alter);pitch_node.insert(1,cc)
            for child in node.findall('accidental'):node.remove(child)
            if c['explicit_sign']is not None:
                aa=ET.Element('accidental');aa.text={-2:'flat-flat',-1:'flat',0:'natural',1:'sharp',2:'double-sharp'}[alter];tags=['time-modification','stem','notehead','notehead-text','staff','beam','notations','lyric'];idx=next((i for i,q in enumerate(node)if q.tag in tags),len(node));node.insert(idx,aa)
            changes.append({'ordinal':ordinal,'measure':n['measure'],'before_pitch':[n['step'],n['alter'],n['octave']],'after_pitch':c['after_pitch']})
    after=read(root);assert len(notes)==len(after)
    for a,b in zip(notes,after):assert all(a[k]==b[k]for k in FIELDS if k not in ['step','alter','octave'])
    check=copy.deepcopy(root);pitched=read(check)
    for ordinal,node in original_nodes.items():
        old=pitched[ordinal]['node'];parent=next(m for m in check.findall('part/measure')if old in list(m));parent[list(parent).index(old)]=node
    if ET.tostring(check)!=before:raise ValueError('Unrelated XML changed')
    output.parent.mkdir(parents=True,exist_ok=True);ET.ElementTree(root).write(output,encoding='utf8',xml_declaration=True)
    return {'changes':changes,'source_replanned':True,'note_inventory_and_clock_unchanged':True,'exact_reverse_xml_restored':True,'candidate_sha256':sha(output),'reference_used':False}
