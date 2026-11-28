from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';s=(ROOT/'rhythm/source_alternating_export.py').read_text(encoding='utf-8')
s=s.replace("{r['ordinal']for r in proposal['source_rows']}","{r['baseline_ordinal']for r in proposal['source_rows']}")
s=s.replace("baseline[r['ordinal']][k]","baseline[r['baseline_ordinal']][k]")
s=s.replace("baseline[r['ordinal']]['duration']","baseline[r['baseline_ordinal']]['duration']").replace("baseline[r['ordinal']]['node']","baseline[r['baseline_ordinal']]['node']")
s=s.replace("for r in proposal['source_rows']):\n            withheld.append({'measure':mi,'reason':'source_value_change_requires_separate_exporter'})","for r in proposal['source_rows']if not r['new_source_role']):\n            withheld.append({'measure':mi,'reason':'source_value_change_requires_separate_exporter'})")
needle="        accepted.append((proposal,bindings,restbindings))"
assert s.count(needle)==1
s=s.replace(needle,"""        bybase=collections.defaultdict(list)
        for r in proposal['source_rows']:bybase[r['baseline_ordinal']].append(r)
        for index,roles in bybase.items():
            if len(roles)==1:assert not roles[0]['new_source_role'];continue
            assert len(roles)==2 and sum(r['new_source_role']for r in roles)==1
            assert len({r['head_id']for r in roles})==1 and {r['value']['up']for r in roles}=={True,False}
            assert len([r for r in roles if r['value']['beam_level']>0])==1 and len([r for r in roles if r['type']=='quarter'and r['value']['beam_level']==0])==1
            assert bindings[index].find('tie')is None and not any(len(n)for n in bindings[index].findall('notations'))
        accepted.append((proposal,bindings,restbindings))""")
needle="            node=copy.deepcopy(restbindings[r['token_index']]if r.get('rest')else bindings[r['ordinal']])"
assert s.count(needle)==1
s=s.replace(needle,"""            if r.get('new_source_role'):
                node=ET.Element('note');source=bindings[r['baseline_ordinal']]
                node.append(copy.deepcopy(source.find('pitch')))
                ET.SubElement(node,'type').text=r['type']
                for _ in range(r['dots']):ET.SubElement(node,'dot')
                ET.SubElement(node,'staff').text=r['staff']
            else:node=copy.deepcopy(restbindings[r['token_index']]if r.get('rest')else bindings[r['baseline_ordinal']])""")
needle="    assert counter(before)==counter(after),'All pitch, count, value, rest and staff identities must remain'"
assert s.count(needle)==1
s=s.replace(needle,"""    expected=counter(before);pitched_primary=[e for e in analyze(Path(plan['primary']))[1]if not e['rest']]
    for proposal,_,_ in accepted:
        for r in proposal['source_rows']:
            if not r['new_source_role']:continue
            e=copy.deepcopy(pitched_primary[r['baseline_ordinal']]);e.update(onset=r['onset'],duration=r['duration'],type=r['type'],dots=r['dots'],chord=False,voice=str(r['role']+1))
            expected[tuple(e[k]for k in keys)]+=1
    assert expected==counter(after),'Only independently proved shared-head roles may add note values'""")
s=s.replace("'note_count_pitch_duration_type_dots_staff_preserved':True","'all_existing_pitch_duration_type_dots_staff_preserved':True,'only_proved_shared_head_roles_added':True")
s=s.replace("OUT=ROOT/'round36'","OUT=ROOT/'round38'")
target=OUT/'export_shared_clock.py';assert not target.exists();target.write_text(s,encoding='utf-8');print('Created guarded shared-role exporter.')
