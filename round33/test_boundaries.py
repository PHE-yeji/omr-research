import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round33'))
from xml_boundaries import repair_tree,canonical,apply
OUT=ROOT/'round33/controls';OUT.mkdir(exist_ok=True);rows=[]
note='<note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>'
def tree(content):return ET.fromstring('<score-partwise><part id="P1">'+content+'</part></score-partwise>')
def check(name,content,verify):
    root=tree(content);out,audit=repair_tree(root,homr_forward_repeat_convention=True);verify(root,out,audit);rows.append({'name':name,'passed':True,'changes':audit['changes'],'withheld':audit['withheld']})
def unchanged(root,out,audit):assert canonical(root)==canonical(out)and not audit['changes']
def moved(root,out,audit):
    assert len(out.findall('part/measure'))==1 and len(audit['changes'])==1
    assert out.find('part/measure/barline/ending').get('type')=='stop'
check('terminal_volta_moves_to_previous_right',f'<measure number="1">{note}<barline location="right"><repeat direction="backward"/></barline></measure><measure number="2"><barline location="right"><ending number="1" type="stop"/></barline></measure>',moved)
check('real_measure_rest_never_removed','<measure number="1"><note><rest measure="yes"/><duration>4</duration></note></measure>',unchanged)
check('timed_forward_never_removed','<measure number="1"><forward><duration>4</duration></forward></measure>',unchanged)
check('backup_container_never_removed','<measure number="1"><backup><duration>4</duration></backup></measure>',unchanged)
check('direction_never_removed','<measure number="1"><direction><direction-type><words>tacet</words></direction-type></direction></measure>',unchanged)
check('genuinely_empty_measure_not_guessed','<measure number="1"/>',unchanged)
check('identified_empty_measure_preserved',f'<measure number="1">{note}</measure><measure number="2" id="protected-boundary"><barline location="right"><ending number="1" type="stop"/></barline></measure>',unchanged)
check('unknown_boundary_attributes_preserved',f'<measure number="1">{note}</measure><measure number="2"><barline location="right" segno="boundary-link"><ending number="1" type="stop"/></barline></measure>',unchanged)
check('unconfirmed_meter_context_not_moved',f'<measure number="1"><attributes><time><beats>3</beats><beat-type>4</beat-type></time></attributes></measure><measure number="2">{note}</measure>',unchanged)
check('unsupported_divisions_not_moved',f'<measure number="1"><attributes><divisions>8</divisions></attributes></measure><measure number="2">{note}</measure>',unchanged)
check('terminal_context_without_next_not_removed',f'<measure number="1">{note}</measure><measure number="2"><attributes><key><fifths>2</fifths></key></attributes></measure>',unchanged)
check('opening_ending_without_previous_not_removed',f'<measure number="1"><barline location="right"><ending number="1" type="stop"/></barline></measure><measure number="2">{note}</measure>',unchanged)
check('conflicting_volta_is_atomic',f'<measure number="1">{note}<barline location="right"><ending number="2" type="stop"/></barline></measure><measure number="2"><barline location="right"><ending number="1" type="stop"/></barline></measure>',unchanged)
check('ambiguous_empty_right_forward_preserved',f'<measure number="1">{note}</measure><measure number="2"><barline location="right"><repeat direction="forward"/><ending number="2" type="start"/></barline></measure>',unchanged)
check('bare_empty_right_forward_not_guessed',f'<measure number="1">{note}</measure><measure number="2"><barline location="right"><repeat direction="forward"/></barline></measure>',unchanged)
def context(root,out,audit):
    mm=out.findall('part/measure');assert len(mm)==1 and mm[0].findtext('attributes/key/fifths')=='-4' and mm[0].find('print').get('new-system')=='yes'
check('print_key_transfer_preserves_next_boundary',f'<measure number="1"><print new-system="yes"/><attributes><key><fifths>-4</fifths></key></attributes></measure><measure number="2">{note}</measure>',context)
def forward(root,out,audit):assert out.find('part/measure/barline[@location="left"]/repeat').get('direction')=='forward'and len(audit['changes'])==1
check('homr_right_forward_to_left',f'<measure number="1">{note}<barline location="right"><repeat direction="forward"/></barline></measure>',forward)
source=ROOT/'round33/joplin-development-v2.musicxml';target=OUT/'idempotent.musicxml';audit=apply(source,target,homr_forward_repeat_convention=True);assert target.read_bytes()==source.read_bytes()and not audit['changes'];rows.append({'name':'actual_joplin_byte_idempotence','passed':True})
root=tree(f'<measure number="1">{note}<barline location="right"><repeat direction="forward"/></barline></measure>');out,audit=repair_tree(root);unchanged(root,out,audit);rows.append({'name':'unknown_exporter_forward_not_guessed','passed':True})
(OUT/'results.json').write_text(json.dumps({'passed':len(rows),'total':19,'all_passed':len(rows)==19,'rows':rows},indent=2));print(json.dumps({'passed':len(rows),'total':19,'all_passed':len(rows)==19}))
