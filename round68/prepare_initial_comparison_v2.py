from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68';target=O/'assemble_initial_prediction_v2.py';assert not target.exists();s=(O/'assemble_initial_prediction.py').read_text();old="tree.write(candidate,encoding='utf-8',xml_declaration=True);(out/'attribute-order-audit.json').write_text(json.dumps({'changes':changes,'all_note_xml_bytes_unchanged':True},indent=2));schema().assertValid(etree.parse(str(candidate)))";assert s.count(old)==1
new="""note_tags=['grace','cue','chord','pitch','unpitched','rest','duration','tie','instrument','footnote','level','voice','type','dot','accidental','time-modification','stem','notehead','notehead-text','staff','beam','notations','lyric','play','listen'];note_changes=[]
for i,n in enumerate(tree.findall('part/measure/note')):
 oldtags=[c.tag for c in n];old_children=sorted(ET.tostring(c)for c in n);oldattrs=dict(n.attrib);n[:]=sorted(n,key=lambda c:note_tags.index(c.tag)if c.tag in note_tags else len(note_tags))
 assert old_children==sorted(ET.tostring(c)for c in n)and oldattrs==n.attrib
 if oldtags!=[c.tag for c in n]:note_changes.append({'ordinal':i,'before':oldtags,'after':[c.tag for c in n]})
tree.write(candidate,encoding='utf-8',xml_declaration=True);(out/'schema-child-order-audit.json').write_text(json.dumps({'attribute_changes':changes,'note_changes':note_changes,'all_note_child_xml_bytes_and_attributes_unchanged':True,'note_order_unchanged':True},indent=2));schema().assertValid(etree.parse(str(candidate)))"""
s=s.replace(old,new);compile(s,str(target),'exec');target.write_text(s)
