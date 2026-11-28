from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';s=(ROOT/'rhythm/source_quantized_clock.py').read_text(encoding='utf-8');start=s.index('def value(');end=s.index('\ndef physical_bars(',start)
helper='''def value(gray,head,staff,u):
    from source_contested_support import roles
    from source_joined_values import read as joined
    vv=roles(gray,head,staff,u)
    if len(vv)==1:return vv[0]
    if vv:return None
    return joined(gray,head,staff,u)
'''
s=s[:start]+helper+s[end:]
s=s.replace("gray=cv2.imread(str(image),0);seg=copy.deepcopy(segmentation);", "gray=cv2.imread(str(image),0);from source_hollow_centres import refine\n    seg=refine(gray,segmentation,unit);")
s=s.replace("    assigned,_=assign(notes,seg,[],gray,2,{1:0},written_index);tagged=replay(tt,[]);", "    from source_clef_context import build as clef_context,at as clef_at\n    from source_typed_assignment import bind\n    context=clef_context(gray,seg,tt);assigned,shared=bind(notes,seg,gray,unit,written_index,context);tagged=replay(tt,[]);")
s=s.replace("        if any(c.tag=='attributes'and any(p.tag in ['note','forward','backup']for p in list(m)[:j])for j,c in enumerate(m)):continue", "        paired=[p for p in shared if all(notes[i]['measure']==mi for i in p['existing_note_ordinals'])]\n        if not paired:continue")
s=s.replace("        if len({a['head_id']for a in aa})!=len(aa):continue", "        duplicates=[(hid,[i for(i,n),a in zip(nn,aa)if a['head_id']==hid])for hid in {a['head_id']for a in aa}if sum(a['head_id']==hid for a in aa)>1]\n        if any(not any(p['head_id']==hid and set(p['existing_note_ordinals'])==set(owners)for p in paired)for hid,owners in duplicates):continue")
needle="            h=a['head'];geo=ledger(h,seg['staffs'][a['staff_index']],n['clef'],gray);vv=value(gray,h,seg['staffs'][a['staff_index']],u)"
code="""            h=a['head'];actual=clef_at(context,a['staff_index'],h['center'][0])
            if actual is None or tuple(n['clef'])!=tuple(actual[0]):valid=False;break
            geo=ledger(h,seg['staffs'][a['staff_index']],actual[0],gray)
            if a.get('typed_shared_body'):
                from source_contested_support import roles as source_roles
                possible=[r for r in source_roles(gray,h,seg['staffs'][a['staff_index']],u)if(r['type'],r['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))]
                vv=possible[0]if len(possible)==1 else None
            else:vv=value(gray,h,seg['staffs'][a['staff_index']],u)"""
assert s.count(needle)==1;s=s.replace(needle,code)
s=s.replace("        if not any(r['value'].get('quantization_proof')for r in rr):continue", "        if not paired:continue")
needle="        for r in rr:r.update(baseline_ordinal=r['ordinal'],new_source_role=False)"
code="""        clef_events=[];valid=True
        for j,child in enumerate(m):
            if child.tag!='attributes':continue
            midbar=any(p.tag in ['note','backup','forward']for p in list(m)[:j])
            if not midbar:continue
            if any(c.tag!='clef'for c in child):valid=False;break
            onsets=[];clef_proofs=[]
            for clef in child.findall('clef'):
                staff=clef.get('number','1');si=sis[int(staff)-1];wanted=(clef.findtext('sign'),int(clef.findtext('line','2')),int(clef.findtext('clef-octave-change','0')))
                contexts=context['by_staff'].get(si,context['by_staff'].get(str(si),[]))
                options=[r for r in contexts if r['accepted']and(r['sign'],r['line'],r['octave_change'])==wanted and lb['x']<r['source_x']<rb['x']]
                if len(options)!=1:valid=False;break
                cp=options[0];following=[r for r in rr if r['staff']==staff and r['x']>cp['box'][0]+cp['box'][2]+.2*u]
                if not following:valid=False;break
                first=min(following,key=lambda r:r['x']);onsets.append(first['onset']);clef_proofs.append(cp)
            if not valid or len(set(onsets))!=1:valid=False;break
            clef_events.append({'onset':onsets[0],'xml':ET.tostring(child,encoding='unicode'),'proofs':clef_proofs})
        if not valid:review.append({'measure':mi,'reason':'midbar_actual_clef_schedule_unproved'});continue
"""
assert s.count(needle)==1;s=s.replace(needle,code+needle)
s=s.replace("'omitted_generator_rests':omitted_rests", "'omitted_generator_rests':omitted_rests,'paired_existing_roles':paired,'source_clef_events':clef_events,'hollow_seed_refinements':seg.get('hollow_seed_refinements',[])")
(OUT/'source_paired_clock.py').write_text(s,encoding='utf-8');print('Derived typed existing-role clock and source clef scheduling.')
