"""A prior source accidental repair must survive the later beam pitch pass."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_identity_pitch import apply
from score_mapping import read_notes
record=next(v for v in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())if v['case']=='op27');base=Path(record['candidate']);p=json.loads((ROOT/'round24/old-regression-final/op27/plan.json').read_text());change=p['proposals'][0];root=ET.parse(base).getroot();notes=read_notes(root);target=next(n for n in notes if n['measure']==change['measure']and n['staff']==change['staff']and n['onset']==read_notes(ET.parse(p['primary']).getroot())[change['note_ordinal']]['onset']and n['step']==change['new_step']and n['octave']==change['new_octave']);previous=[n for n in notes if n['measure']==target['measure']and n['staff']==target['staff']and n['step']==target['step']and n['octave']==target['octave']and n is not target]
assert previous;earlier=previous[0]['node'];alter=earlier.find('pitch/alter')
if alter is None:alter=ET.SubElement(earlier.find('pitch'),'alter')
alter.text='-1';ET.SubElement(earlier,'accidental').text='flat';OUT=ROOT/'round24/candidate-state-control';OUT.mkdir(exist_ok=True);source=OUT/'with-prior-source-flat.musicxml';ET.ElementTree(root).write(source,encoding='utf-8',xml_declaration=True);out=OUT/'candidate.musicxml';audit=apply(p,source,out)
passed=not audit['changes']and any(v['reason']=='earlier_candidate_nonkey_accidental_state_requires_source_resolution'for v in audit['not_applied']);(OUT/'results.json').write_text(json.dumps({'prior_source_accidental_carry_preserved':passed,'audit':audit},indent=2));print('prior source accidental carry preserved',passed);assert passed
