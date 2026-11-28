"""Derive guarded value/rest transaction from exact existing source bindings."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';s=(ROOT/'rhythm/source_shared_export.py').read_text(encoding='utf-8');s=s[:s.index("if __name__=='__main__':")]
s=s.replace('changes=[];withheld=[];accepted=[]','changes=[];withheld=[];accepted=[];removed_rest_events={}')
s=s.replace("'grace','chord']", "'grace','chord','clef']")
start=s.index('        # This exporter repairs scheduling only.');end=s.index('        oldm=',start);s=s[:start]+s[end:]
s=s.replace("len(arests)!=len(proposal['source_rests'])","len(arests)!=len(proposal['source_rests'])+len(proposal['omitted_generator_rests'])")
needle="        restfields=['staff','voice','onset','duration','type','dots','grace','actual_notes','normal_notes']"
code="""        if any(c.tag not in ['attributes','print','note','backup','forward','barline']for c in newm)or any(c.tag=='attributes'and any(q.tag in ['note','backup','forward']for q in list(newm)[:j])for j,c in enumerate(newm)):
            withheld.append({'measure':mi,'reason':'current_context_attachment_not_proved'});continue
        current_times=[r for r in analyze(candidate)[0]['time_changes']if r['measure_index']<=mi]
        if not current_times or not str(current_times[-1]['beats']).isdigit()or not str(current_times[-1]['beat_type']).isdigit()or F(int(current_times[-1]['beats'])*4,int(current_times[-1]['beat_type']))!=F(proposal['source_bar_length']):
            withheld.append({'measure':mi,'reason':'current_meter_context_changed'});continue
"""
assert s.count(needle)==1;s=s.replace(needle,code+needle)
needle="        if not valid:withheld.append({'measure':mi,'reason':'rest_identity_not_unique'});continue"
replacement="""        removed_events=[]
        for omitted in proposal['omitted_generator_rests']:
            expected_identity=token_rest_identity.get(omitted['token_index'])
            options=[i for i,n in enumerate(brests)if i not in used and rsig(actual_rest_rows[i])==expected_identity]
            if len(options)!=1:valid=False;break
            i=options[0];node=brests[i]
            if node.attrib or any(c.tag not in ['rest','duration','voice','type','dot','staff','notations']for c in node)or any(len(c)for c in node.findall('notations')):valid=False;break
            assert omitted['token']['pitch']=='_' and omitted['token']['rhythm'].startswith('note') and not omitted['source_absence']['candidates'] and omitted['independently_blank_region']['accepted']
            used.add(i);removed_events.append(actual_rest_rows[i])
        if len(used)!=len(brests):valid=False
        if not valid:withheld.append({'measure':mi,'reason':'rest_identity_or_protected_content_conflict'});continue
        removed_rest_events[mi]=removed_events"""
assert s.count(needle)==1;s=s.replace(needle,replacement)
s=s.replace("for tag in ['chord','duration','voice','beam','stem']:","for tag in ['chord','duration','voice','type','dot','beam','stem']:")
s=s.replace("            ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=str(r['role']+1)","            ET.SubElement(node,'type').text=r['type']\n            for _ in range(r['dots']):ET.SubElement(node,'dot')\n            ET.SubElement(node,'duration').text=str(int(F(r['duration'])*grid));ET.SubElement(node,'voice').text=str(r['role']+1)")
start=s.index('    expected=counter(before);');end=s.index('    changed={p[',start)
s=s[:start]+'''    expected=counter(before);pitched_primary=[e for e in analyze(Path(plan['primary']))[1]if not e['rest']]
    for proposal,_,_ in accepted:
        for r in proposal['source_rows']:
            assert not r['new_source_role']
            old=copy.deepcopy(pitched_primary[r['baseline_ordinal']]);expected[tuple(old[k]for k in keys)]-=1
            new=copy.deepcopy(old);new.update(duration=r['duration'],type=r['type'],dots=r['dots']);expected[tuple(new[k]for k in keys)]+=1
        for event in removed_rest_events[proposal['measure']]:expected[tuple(event[k]for k in keys)]-=1
    assert +expected==counter(after),'Only complete-source values and absent generator rests may change'
'''+s[end:]
s=s.replace("'all_existing_pitch_duration_type_dots_staff_preserved':True,'only_proved_shared_head_roles_added':True", "'pitch_staff_note_count_preserved':True,'only_proved_values_and_schedule_changed':True,'removed_unpitched_generator_rest_events':removed_rest_events")
needle="    return {'changes':changes,'withheld':withheld,"
pos=s.index(needle)
verification='''    def semantic_bytes(node):
        node=copy.deepcopy(node)
        for e in node.iter():
            if e.text is not None and not e.text.strip():e.text=None
            if e.tail is not None and not e.tail.strip():e.tail=None
        return ET.tostring(node)
    protected=lambda node:collections.Counter(semantic_bytes(c)for c in node if c.tag not in ['chord','duration','voice','type','dot','beam','stem','accidental'])
    final_notes=read_notes(ET.parse(target).getroot())
    for proposal,bindings,restbindings in accepted:
        for r in proposal['source_rows']:
            original=baseline[r['baseline_ordinal']]
            matches=[n for n in final_notes if n['measure']==proposal['measure']and n['staff']==r['staff']and n['voice']==str(r['role']+1)and n['onset']==r['onset']and n['duration']==r['duration']and all(n[k]==original[k]for k in ['step','alter','octave'])]
            assert len(matches)==1 and protected(matches[0]['node'])==protected(bindings[r['baseline_ordinal']]),'Surviving pitch/expression content changed'
'''
s=s[:pos]+verification+s[pos:]
s=s.replace("'pitch_staff_note_count_preserved':True,", "'pitch_staff_note_count_preserved':True,'all_retained_pitch_expression_children_preserved':True,")
(OUT/'source_quantized_export.py').write_text(s,encoding='utf-8');print('Derived value/rest exporter; previous transactions unchanged.')
