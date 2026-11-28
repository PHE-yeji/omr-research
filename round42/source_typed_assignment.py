"""Bind two existing notes to two independently read roles on one real body."""
import collections,copy
from source_assignment import assign
from source_contested_support import roles
from source_clef_context import at as clef_at
from ledger_pitch import read as ledger
def bind(notes,seg,gray,u,position,context):
    assigned,ctx=assign(notes,seg,[],gray,2,{1:0},position);assigned=copy.deepcopy(assigned);owned=collections.defaultdict(list)
    for i,a in assigned.items():owned[a['head_id']].append(i)
    proofs=[];used=set()
    for i,n in enumerate(notes):
        if i in assigned or n['grace']or n['chord']or n['node'].find('time-modification')is not None:continue
        point=n['token'].get('image_coordinates');si=ctx.get(i,{}).get('staff_index')
        if point is None or si is None:continue
        candidates=[]
        for hid,h in enumerate(seg['heads']):
            x,y=h['center']
            # Vertical decoder attention can fall between systems. An
            # already owned, exact same-pitch/staff/onset body supplies the
            # physical staff context; source clef and geometry still decide.
            if abs(x-point[0])>2*u:continue
            actual=clef_at(context,si,x)
            if actual is None or tuple(n['clef'])!=tuple(actual[0]):continue
            geo=ledger(h,seg['staffs'][si],actual[0],gray)
            if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):continue
            rr=roles(gray,h,seg['staffs'][si],u)
            if len(rr)!=2 or {r['up']for r in rr}!={True,False}:continue
            matches=[r for r in rr if(r['type'],r['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))]
            if len(matches)!=1:continue
            owners=owned[hid]
            if len(owners)!=1:continue
            j=owners[0];other=notes[j];a=assigned[j]
            if j in used or a['assignment_ambiguous']or a.get('reading_order_conflict'):continue
            if any(n[k]!=other[k]for k in ['part','measure','staff','step','alter','octave','onset']):continue
            alternatives=[r for r in rr if r not in matches]
            if len(alternatives)!=1 or(alternatives[0]['type'],alternatives[0]['dots'])!=(other['node'].findtext('type'),len(other['node'].findall('dot'))):continue
            candidates.append((hid,j,a,rr))
        if len(candidates)!=1:continue
        hid,j,a,rr=candidates[0];assigned[i]={**a,'typed_shared_body':True,'co_owner':j};assigned[j]={**a,'typed_shared_body':True,'co_owner':i};used|={i,j};proofs.append({'head_id':hid,'existing_note_ordinals':[i,j],'source_roles':rr,'both_existing_predictions_real':True,'notes_added_or_deleted':0,'reference_used':False})
    return assigned,proofs
