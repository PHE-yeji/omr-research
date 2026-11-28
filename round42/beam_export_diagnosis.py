"""Audit the actual exported beam sequence without rewriting the candidate."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(ROOT/'scripts')]
from score_mapping import read_notes
manifest=json.loads((OUT/'entrypoint-final/manifest.json').read_text());candidate=Path(manifest['pages'][2]['candidate']);notes=[n for n in read_notes(ET.parse(candidate).getroot())if n['measure']==9];opened={};errors=[]
for n in notes:
    for b in n['node'].findall('beam'):
        key=(n['voice'],b.get('number','1'));text=b.text
        if text=='begin':
            if opened.get(key):errors.append({'reason':'begin_before_previous_beam_end','voice':key[0],'beam_level':key[1],'onset':n['onset'],'pitch':[n['step'],n['octave']]})
            opened[key]=True
        elif text=='end':opened[key]=False
for key,is_open in opened.items():
    if is_open:errors.append({'reason':'unclosed_beam','voice':key[0],'beam_level':key[1]})
assert len(errors)==4
result={'actual_candidate':str(candidate),'source_label':42,'beam_sequence_pass':False,'errors':errors,'cause':'Overlapping physically proved pairs overwrite the middle member with another begin in each three-head group.','next_required_fix':'Merge connected same-role source rail pairs into complete source groups before assigning begin/continue/end; rerun scoped controls, actual entrypoint and rendering.','note_fields_native_playback_20_of_20_still_verified':True,'candidate_not_modified':True,'general_goal_complete':False};(OUT/'beam-export-diagnosis.json').write_text(json.dumps(result,indent=2));print(json.dumps({'beam_sequence_pass':False,'duplicate_begins':len(errors),'candidate_not_modified':True}))
