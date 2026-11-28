"""Unify decoder-fragmented initial chords using actual owned source heads.

Only existing notes are regrouped. No pitches, durations, note count or
source attack positions are invented. Leave fused/unassigned heads alone.
"""
import collections,xml.etree.ElementTree as ET
from fractions import Fraction
from source_clock import head_ink

def repair(graph,notes,assignments,gray,unit):
    bytoken={n['token']['token_index']:(n,assignments.get(i))for i,n in enumerate(notes)}
    groups=collections.defaultdict(list);proof=[]
    for e in graph['extra_events']:
        if e['kind']!='preserved_note'or e['grace']:continue
        n,a=bytoken[e['token']['token_index']]
        if a is None or a['assignment_ambiguous']or a.get('reading_order_conflict'):continue
        aa=[x for x in graph['attacks']if x['measure']==n['measure']and x['system_index']==a['staff_index']//2]
        if not aa or Fraction(n['onset'])!=0:continue
        x=a['head']['center'][0]
        if x>=min(t['x']for t in aa)-unit:continue
        if not head_ink(gray,a,unit)['accepted']:continue
        groups[n['part'],n['measure'],n['staff'],a['staff_index'],n['onset'],n['duration']].append((e,n,a))
    for key,members in groups.items():
        if len(members)<2 or len({e['source_voice']for e,n,a in members})<2:continue
        xx=[a['head']['center'][0]for e,n,a in members]
        if max(xx)-min(xx)>.7*unit:continue
        voice,count=collections.Counter(e['source_voice']for e,n,a in members).most_common(1)[0]
        if count<=len(members)/2:continue
        # Entire copied chord groups must lie in this same verified column.
        identities={e['source_chord_group']for e,n,a in members}
        all_members=[e for e in graph['extra_events']if e['kind']=='preserved_note'and e['token']['measure']==key[1]
                     and e['token']['staff']==key[2]and e['source_chord_group']in identities]
        if len(all_members)!=len(members):continue
        ordered=sorted(members,key=lambda row:row[0]['source_note_order']);identity=min(identities)
        proof.append({'part':key[0],'measure':key[1],'staff':key[2],'source_onset':key[4],
            'old_voices':[e['source_voice']for e,n,a in ordered],'new_voice':voice,
            'actual_head_ids':[a['head_id']for e,n,a in ordered],
            'actual_head_centers':[a['head']['center']for e,n,a in ordered],
            'token_indices':[e['token']['token_index']for e,n,a in ordered],
            'reference_used':False,'kind':'same_source_column_initial_chord'})
        for i,(e,n,a)in enumerate(ordered):
            node=ET.fromstring(e['node_xml'])
            for c in node.findall('chord'):node.remove(c)
            if i:node.insert(0,ET.Element('chord'))
            node.find('voice').text=voice
            e.update(node_xml=ET.tostring(node,encoding='unicode'),source_voice=voice,
                source_chord_group=identity,chord=i>0,source_chord_regrouped=True)
    graph['source_prefix_chord_repairs']=proof
    # Decoder voice numbers inside a cross-staff run may differ from the
    # established initial chord. Attach a complete rail to the sole actual
    # initial column on the physical staff where that rail starts.
    rails=collections.defaultdict(list)
    for a in graph['attacks']:
        if a.get('cross_staff_beam'):rails[a['measure'],a['beam_id']].append(a)
    bindings=[]
    for(mi,bid),attacks in rails.items():
        first=min(attacks,key=lambda a:(a['system_index'],a['x']))
        choices=[]
        for staff in ['1','2']:
            pp=[e for e in graph['extra_events']if e['kind']=='preserved_note'and e['token']['measure']==mi
                and e['token']['staff']==staff and Fraction(e['source_onset'])==0 and not e['grace']
                and e['token']['image_coordinates'][0]<first['x']-unit]
            own=[bytoken[e['token']['token_index']][1]for e in pp]
            own=[a for a in own if a is not None and not a['assignment_ambiguous']and head_ink(gray,a,unit)['accepted']]
            if len(pp)>=2 and len(own)>=1 and len({e['source_voice']for e in pp})==1 and 'source_rail_y'in first:
                mean=sum(a['head']['center'][1]for a in own)/len(own)
                choices.append((abs(mean-first['source_rail_y']),pp))
        choices.sort(key=lambda x:x[0])
        if not choices or len(choices)>1 and choices[1][0]-choices[0][0]<unit:continue
        prefixes=choices[0][1]
        voices={e['source_voice']for e in prefixes}
        if len(voices)!=1 or len(prefixes)<2:continue
        ids=[bytoken[e['token']['token_index']][1]for e in prefixes]
        supported=[a for a in ids if a is not None and not a['assignment_ambiguous']and head_ink(gray,a,unit)['accepted']]
        if len(supported)<1:continue
        xx=[a['head']['center'][0]for a in supported]
        if max(xx)-min(xx)>.7*unit:continue
        wanted=next(iter(voices));old=sorted({a['logical_voice']for a in attacks})
        if old!=[wanted]:
            bindings.append({'measure':mi,'beam_id':bid,'old_voices':old,'new_voice':wanted,
                'source_prefix_owned_heads':[a['head_id']for a in supported],'reference_used':False})
            for a in attacks:a['logical_voice']=wanted
    graph['source_beam_prefix_voice_bindings']=bindings
    return graph
