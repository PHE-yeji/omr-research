"""Add only source-proved centered syllables to actual final candidate nodes."""
import copy
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
from source_centered_lyric import plan
from run_checks import schema
from lxml import etree
from xml_events import analyze

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(work,page,output):
    output=Path(output);assert not output.exists();folder=f'{work}/page-{page:02}'
    base=ROOT/'round76/final-candidates-v1'/folder/'candidate.musicxml'
    pitch=ROOT/'round74/source-pitch-candidates-v1'/folder/'candidate.musicxml'
    case=ROOT/'round73/copisteria-first-v1'/folder
    rowsfile=ROOT/'round76/source-enriched-rows-v1'/folder/'rows.json';data=load(rowsfile)
    gray=cv2.imread(str(case/'source.png'),0);assert sha(case/'source.png')==data['source']['sha256']
    p=plan(case,pitch,data['rows'],gray)
    root=ET.parse(base).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'))
    clock=load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')
    removed={int(i)for i,r in clock['synthetic_tail_changes'].items()if r['remove']}
    retained=[i for i in range(len(list(ET.parse(pitch).getroot().iter('note'))))if i not in removed]
    assert len(retained)==len(notes);native=dict(zip(retained,notes))
    additions=[];review=[]
    for proposal in p['proposals']:
        rid=proposal['row_id'];row=next(r for r in data['rows']if r['row_id']==rid)
        same_staff=[r for r in data['rows']if r['staff_index']==row['staff_index']
            and any(len(c['text'])==1 and '\u4e00'<=c['text']<='\u9fff'for s in r['segments']for c in s['characters'])]
        verse=str(next(i for i,r in enumerate(same_staff,1)if r['row_id']==rid))
        ordinal=proposal['note_ordinal_with_rests'];target=native[ordinal]
        if any(l.get('number','1')==verse for l in target.findall('lyric')):
            review.append({'proposal':proposal,'reason':'existing_lyric_at_source_first_attack_retained'});continue
        identity=json.dumps([sha(case/'source.png'),rid,proposal['source_box'],ordinal,verse],sort_keys=True)
        lid='source-centered-lyric-'+hashlib.sha256(identity.encode()).hexdigest()[:20]
        lyric=ET.SubElement(target,'lyric',{'id':lid,'number':verse,'placement':'below'})
        ET.SubElement(lyric,'syllabic').text='single';ET.SubElement(lyric,'text').text=proposal['text']
        additions.append({**proposal,'id':lid,'verse':verse,'source_row_id':rid})
    output.mkdir(parents=True);file=output/'candidate.musicxml'
    ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));assert analyze(file)==analyze(base)
    restored=copy.deepcopy(root);added={r['id']for r in additions}
    for note in restored.iter('note'):
        for lyric in note.findall('lyric'):
            if lyric.get('id')in added:note.remove(lyric)
    assert ET.tostring(restored)==ET.tostring(original)
    inputs=[base,pitch,case/'source.png',rowsfile,ROOT/'round72/homr-first-v1'/folder/'segmentation.json',
        ROOT/'round73/source-provenance-v1'/folder/'provenance.json']
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'additions':additions,'review':review,
        'plan':p,'all_previous_xml_nodes_preserved':True,'all_actual_music_events_preserved':True,
        'schema_valid':True,'melisma_extensions_invented':False,'reference_used':False,
        'inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs],
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
