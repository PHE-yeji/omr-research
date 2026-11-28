"""Derive exploratory shared-head role clock from the validated ordinary
clock, keeping every old source gate and adding exact dual-stem evidence.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';s=(ROOT/'rhythm/source_alternating_clock.py').read_text(encoding='utf-8')
helper='''def physical_roles(gray,head,staff,u):
    ordinary=value(gray,head,staff,u)
    if ordinary is not None:return [ordinary]
    from source_flag_anchored import read as anchored_flag
    from source_backbone_values import read as bare_value
    roles=[]
    for up in [True,False]:
        ss=stem(gray,head,u,up)
        if ss is None:continue
        flag=anchored_flag(gray,head,staff,u,up)
        if flag and flag['accepted']:
            roles.append({'up':up,'stem':ss,'type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[flag['level']],'dots':0,'flag':flag,'beam_level':flag['level']});continue
        alternatives=[]
        for kind in WRITTEN:
            if kind=='128th':continue
            for dots in [0,1]:
                if proof:=bare_value(gray,head,staff,u,up,kind,dots):alternatives.append({'up':up,'stem':ss,'type':kind,'dots':dots,'value_proof':proof,'beam_level':proof['stack']['count']})
        if len(alternatives)==1:roles+=alternatives
    if len(roles)==2:
        # Two physically opposite stems, one actual beamed fast role and
        # one genuinely bare quarter. Other ambiguous combinations abstain.
        if {r['up']for r in roles}!={True,False}or len([r for r in roles if r['beam_level']>0])!=1 or len([r for r in roles if r['type']=='quarter'and r['beam_level']==0])!=1:return []
    return roles if 0<len(roles)<=2 else []

'''
s=s.replace('def plan(image,primary,tokens,segmentation,unit):',helper+'def plan(image,primary,tokens,segmentation,unit):')
start=s.index('        for(i,n),a in zip(nn,aa):');stop=s.index('        if not valid:continue',start)
old=s[start:stop]
new='''        for(i,n),a in zip(nn,aa):
            h=a['head'];geo=ledger(h,seg['staffs'][a['staff_index']],n['clef'],gray);roles=physical_roles(gray,h,seg['staffs'][a['staff_index']],u)
            if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step'])or not roles:valid=False;break
            if len(roles)==2:
                existing=[v for v in roles if(v['type'],v['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))]
                if len(existing)!=1 or n['node'].find('tie')is not None or any(len(q)for q in n['node'].findall('notations')):valid=False;break
            for vv in roles:
                is_new=len(roles)==2 and vv not in existing
                ordinal=-(i+1)if is_new else i
                duration=VALUES[vv['type']]*(F(3,2)if vv['dots']else 1);rr.append({'ordinal':ordinal,'baseline_ordinal':i,'new_source_role':is_new,'token_index':n['token']['token_index'],'x':h['center'][0],'head':h,'head_id':a['head_id'],'staff_index':a['staff_index'],'staff':n['staff'],'value':vv,'type':vv['type'],'dots':vv['dots'],'duration':str(duration),'geometry':geo,'source_note':{k:n[k]for k in ['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']}})
'''
s=s[:start]+s[start:].replace(old,new,1)
s=s.replace("if len(fast)<4 or any(r['dots']or r['value'].get('flag')for r in fast):continue","if len(fast)<4 or any(r['dots']for r in fast):continue")
s=s.replace("proofs,covered=coupled_rails(gray,fast,u)","proofs,covered=coupled_rails(gray,[r for r in fast if not r['value'].get('flag')],u)\n        covered.update(r['ordinal']for r in fast if r['value'].get('flag',{}).get('accepted'))")
s=s.replace("'source_note']['duration'],notes[r['ordinal']]['node'].findtext('type'),len(notes[r['ordinal']]['node'].findall('dot')))","'source_note']['duration'],notes[r['baseline_ordinal']]['node'].findtext('type'),len(notes[r['baseline_ordinal']]['node'].findall('dot')))")
s=s.replace("if not changed:continue","if not changed:continue\n        if not any(r.get('new_source_role')for r in rr):continue")
s=s.replace("OUT=ROOT/'round36'","OUT=ROOT/'round38'")
target=OUT/'source_shared_clock.py';assert not target.exists();target.write_text(s,encoding='utf-8');print('Created source-only shared role prototype.')
