"""Repair only schema child order for a same-model comparison assembler."""
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68';target=O/'assemble_initial_prediction.py';assert not target.exists();s=(R/'round67/assemble_initial_prediction.py').read_text();old="schema().assertValid(etree.parse(str(candidate)))";assert s.count(old)==1
new="""before_ordering=out/'candidate-before-attribute-ordering.musicxml';before_ordering.write_bytes(candidate.read_bytes());tree=ET.parse(candidate);allnotes=[ET.tostring(n)for n in tree.findall('part/measure/note')];tags=['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style'];changes=[]
for mi,m in enumerate(tree.findall('part/measure'),1):
 for aa in m.findall('attributes'):
  oldtags=[c.tag for c in aa];aa[:]=sorted(aa,key=lambda c:tags.index(c.tag)if c.tag in tags else len(tags))
  if oldtags!=[c.tag for c in aa]:changes.append({'measure':mi,'before':oldtags,'after':[c.tag for c in aa]})
assert allnotes==[ET.tostring(n)for n in tree.findall('part/measure/note')]
tree.write(candidate,encoding='utf-8',xml_declaration=True);(out/'attribute-order-audit.json').write_text(json.dumps({'changes':changes,'all_note_xml_bytes_unchanged':True},indent=2));schema().assertValid(etree.parse(str(candidate)))"""
s=s.replace(old,new);compile(s,str(target),'exec');target.write_text(s)
