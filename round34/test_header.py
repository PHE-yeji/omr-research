import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/controls';OUT.mkdir(exist_ok=True);sys.path.insert(0,str(ROOT/'round34'))
from header_boundaries import repair_tree,canonical,apply
prefix=(ROOT/'round33/test_boundaries.py').read_text(encoding='utf-8').split("source=ROOT/'round33/joplin-development-v2.musicxml'")[0]
prefix=prefix.replace("str(ROOT/'round33')","str(ROOT/'round34')").replace('from xml_boundaries import','from header_boundaries import').replace("ROOT/'round33/controls'","ROOT/'round34/controls'")
ns={'__file__':str(ROOT/'round34/test_header.py')};exec(compile(prefix,'previous-controls.py','exec'),ns);rows=ns['rows']
header='<measure number="1"><attributes><divisions>4</divisions><time><beats>2</beats><beat-type>4</beat-type></time><staves>1</staves><part-symbol>brace</part-symbol></attributes><attributes><key><fifths>-4</fifths></key><clef number="1"><sign>G</sign><line>2</line></clef></attributes></measure>'
note='<note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>'
following=f'<measure number="2">{note}<barline location="right"><repeat direction="forward"/></barline></measure>'
def run(name,content,expected_removed,known=True):
    root=ET.fromstring('<score-partwise><part id="P1">'+content+'</part></score-partwise>');out,audit=repair_tree(root,homr_forward_repeat_convention=known);removed=[c for c in audit['changes']if c['operation']=='remove_proven_zero_event_boundary_container'];assert bool(removed)==expected_removed
    if expected_removed:
        assert len(out.findall('part/measure'))==1
        assert out.findtext('part/measure/attributes/divisions')=='4'and out.findtext('part/measure/attributes/time/beats')=='2'
    again,second=repair_tree(out,homr_forward_repeat_convention=known);assert canonical(out)==canonical(again)and not second['changes'];rows.append({'name':name,'passed':True,'header_removed':bool(removed)})
run('complete_header_known_homr_forward',header+following,True)
run('unknown_exporter_header_untouched',header+following,False,False)
run('no_start_repeat_header_retained',header+following.replace('<repeat direction="forward"/>',''),False)
run('incomplete_header_no_divisions',header.replace('<divisions>4</divisions>','')+following,False)
run('incomplete_header_no_staves',header.replace('<staves>1</staves>','')+following,False)
run('invalid_divisions_header_retained',header.replace('<divisions>4</divisions>','<divisions>0</divisions>')+following,False)
run('mid_score_header_not_guessed',f'<measure number="0">{note}</measure>'+header+following,False)
run('conflicting_following_divisions_retained',header+following.replace(note,'<attributes><divisions>8</divisions></attributes>'+note),False)
run('conflicting_following_key_retained',header+following.replace(note,'<attributes><key><fifths>2</fifths></key></attributes>'+note),False)
run('unsupported_header_child_retained',header.replace('</attributes>','<transpose><diatonic>0</diatonic><chromatic>0</chromatic></transpose></attributes>',1)+following,False)
run('protected_header_id_retained',header.replace('number="1"','number="1" id="keep"')+following,False)
source=ROOT/'round34/joplin-page2-header.musicxml';target=OUT/'actual-header-idempotent.musicxml';audit=apply(source,target,homr_forward_repeat_convention=True);assert target.read_bytes()==source.read_bytes()and not audit['changes'];rows.append({'name':'actual_header_byte_idempotence','passed':True})
result={'passed':len(rows),'total':len(rows),'all_passed':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
