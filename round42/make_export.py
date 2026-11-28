from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';s=(ROOT/'rhythm/source_quantized_export.py').read_text(encoding='utf-8')
s=s.replace('from score_mapping import read_notes','from source_temporal_notes import read as read_notes')
start=s.index("        if any(c.tag not in ['attributes'");end=s.index('        current_times=',start)
guard='''        if any(c.tag not in ['attributes','print','note','backup','forward','barline']for c in newm):
            withheld.append({'measure':mi,'reason':'current_context_attachment_not_proved'});continue
        def clean_xml(node):
            node=copy.deepcopy(node)
            for c in node.iter():
                if c.text is not None and not c.text.strip():c.text=None
                if c.tail is not None and not c.tail.strip():c.tail=None
            return ET.tostring(node)
        if [clean_xml(n)for n in newm.findall('attributes')]!=[clean_xml(n)for n in oldm.findall('attributes')]:
            withheld.append({'measure':mi,'reason':'current_attribute_inventory_changed'});continue
        actual_mid=[c for j,c in enumerate(newm)if c.tag=='attributes'and any(q.tag in ['note','backup','forward']for q in list(newm)[:j])]
        if [clean_xml(n)for n in actual_mid]!=[clean_xml(ET.fromstring(e['xml']))for e in proposal['source_clef_events']]:
            withheld.append({'measure':mi,'reason':'source_clef_events_do_not_cover_current_attributes'});continue
'''
s=s[:start]+guard+s[end:]
start=s.index("        prefix=[c for c in m if c.tag not in");end=s.index('    raw=target.with_suffix',start)
code='''        prefix=[c for j,c in enumerate(m)if c.tag=='print'or c.tag=='attributes'and not any(q.tag in ['note','backup','forward']for q in list(m)[:j])];tail=[c for c in m if c.tag=='barline'];children=prefix;cursor=F(0);timeline=[]
        for role,rows in streams.items():
            for onset,x,node,r in rows:timeline.append((onset,1,role,x,node))
        for j,event in enumerate(p['source_clef_events']):timeline.append((F(event['onset']),0,-1,j,ET.fromstring(event['xml'])))
        for onset,kind,role,x,node in sorted(timeline,key=lambda r:r[:4]):
            if onset!=cursor:
                movement=ET.Element('backup'if onset<cursor else'forward');ET.SubElement(movement,'duration').text=str(int(abs(onset-cursor)*grid));children.append(movement);cursor=onset
            children.append(node)
            if kind:cursor+=F(int(node.findtext('duration')),grid)
        assert cursor==F(p['source_bar_length'])
        m[:]=children+tail;changes.append({'measure':mi,'notes':len(p['source_rows']),'rests':len(p['source_rests']),'independently_proved_length':p['source_bar_length'],'source_roles':3,'note_onset_changes':len(p['changed_note_ordinals']),'paired_existing_roles':p['paired_existing_roles'],'source_clef_onsets':[e['onset']for e in p['source_clef_events']]})
'''
s=s[:start]+code+s[end:]
s=s.replace("'only_proved_values_and_schedule_changed':True,", "'only_proved_values_and_schedule_changed':True,'source_clef_events_preserved_at_actual_onsets':True,'both_existing_shared_roles_retained':True,")
(OUT/'source_paired_export.py').write_text(s,encoding='utf-8');print('Derived chronological source-clock exporter with timed physical clefs.')
