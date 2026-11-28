"""Transfer only proved pitch fields; keep the original document's other nodes.

The retained v1 writer replay can reclassify slurs as ties after a pitch change.
That interpretation is deliberately not exported without a separate source proof.
"""
import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from source_pitch_outliers import correct as reinterpreted,propose,sha,schema,etree,analyze
from test_pitch_export_preservation import canonical

def correct(case,segmentation,output):
    case,output=Path(case),Path(output);output.mkdir(parents=True,exist_ok=False)
    replay=reinterpreted(case,segmentation,output/'reader-reinterpretation')
    original=ET.parse(case/'source.musicxml').getroot()
    revised=ET.parse(replay['candidate']).getroot()
    target_root=copy.deepcopy(original)
    original_notes=list(original.iter('note'))
    revised_notes=list(revised.iter('note'))
    target_notes=list(target_root.iter('note'))
    changed=[]
    for i,(before,after,target)in enumerate(zip(original_notes,revised_notes,target_notes)):
        bp,ap=before.find('pitch'),after.find('pitch')
        if bp is None:
            assert ap is None
            continue
        fields=lambda n:tuple(n.findtext(k)for k in ['step','alter','octave'])
        ba,aa=before.findtext('accidental'),after.findtext('accidental')
        if fields(bp)==fields(ap)and ba==aa:
            continue
        index=list(target).index(target.find('pitch'))
        target.remove(target.find('pitch'));target.insert(index,copy.deepcopy(ap))
        if ba!=aa:
            if target.find('accidental')is not None:target.remove(target.find('accidental'))
            if after.find('accidental')is not None:
                followers=['time-modification','stem','notehead','notehead-text','staff','beam','notations','lyric','play','listen']
                at=next((j for j,n in enumerate(target)if n.tag in followers),len(target))
                target.insert(at,copy.deepcopy(after.find('accidental')))
        changed.append(i)
    assert canonical(original)==canonical(target_root),'Only pitch fields and explicit accidental glyph may change'
    candidate=output/'candidate.musicxml'
    ET.ElementTree(target_root).write(candidate,encoding='utf-8',xml_declaration=True)
    assert analyze(candidate)==analyze(Path(replay['candidate']))
    validator=schema();tree=etree.parse(str(candidate))
    audit={**replay,'candidate':str(candidate.resolve()),'candidate_sha256':sha(candidate),
        'schema_valid':validator.validate(tree),'schema_errors':[str(e)for e in validator.error_log],
        'all_nonpitch_nodes_including_slurs_ties_and_marks_preserved':True,
        'unproved_writer_reinterpretations_exported':False,
        'pitch_field_transfer_note_ordinals':changed,
        'retained_unexported_writer_replay':replay['candidate']}
    (output/'audit.json').write_text(json.dumps(audit,indent=2))
    return audit
