"""Independently reverse all28 transformations and verify preserved evidence."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round79'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
from lxml import etree
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(node):
    n=copy.deepcopy(node)
    for c in n.iter():
        c.tail=None
        if c.text is not None and not c.text.strip():c.text=None
    return ET.tostring(n)
def reverse_note_edits(root,edits):
    root=copy.deepcopy(root);nodes=list(root.iter('note'));parents={id(c):m for m in root.iter()for c in m}
    for e in reversed(edits):
        old=nodes[e['ordinal']];m=parents[id(old)];at=list(m).index(old);new=ET.fromstring(e['old_note_xml']);new.tail=old.tail;m.remove(old);m.insert(at,new)
    return root

if __name__=='__main__':
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round72/ocr-v4-first-seal.json',ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round76/checkpoint-files-v3.json',ROOT/'round77/checkpoint-files-v2.json',ROOT/'round78/checkpoint-files-v4.json',ROUND/'frozen-before-complete-bar-transcription-v1.json']
    manifests+=list(ROUND.glob('*/frozen-inputs.json'));unique={};preserved={}
    for manifest in manifests:
        data=load(manifest);data=data if isinstance(data,list)else data['files'];preserved[str(manifest)]=len(data)
        for p in data:
            if p['path']in unique:assert unique[p['path']]==p['sha256']
            unique[p['path']]=p['sha256']
    for i,(file,digest)in enumerate(unique.items(),1):
        assert sha(file)==digest,file
        if i%200==0:print('preserved',i,len(unique),flush=True)
    for work in load(ROOT/'round72/source-inventory.json')['works']:
        assert sha(work['local_copy'])==work['sha256']
    pages=[];inserted=0;newlyrics=0;beamed=0;slurs=0
    rendered={(r['work'],r['page']):r for r in load(ROUND/'final-render-v2/results.json')['pages']}
    validator=schema()
    for page in load(ROUND/'final-candidates-v2/results.json')['pages']:
        folder=f"{page['work']}/page-{page['page']:02}";base=ROOT/'round78/final-candidates-v4'/folder/'candidate.musicxml'
        music=ROUND/'music-recovery-v1'/folder/'candidate.musicxml';ma=load(music.with_name('audit.json'));mr=ET.parse(music).getroot()
        assert sha(music)==ma['candidate_sha256']
        for p in ma['source_plan']['inputs']:assert sha(p['path'])==p['sha256']
        added={r['new_note_ordinal']for r in ma['insertions']};old=ET.parse(base).getroot()
        assert [ET.tostring(n)for i,n in enumerate(mr.iter('note'))if i not in added]==[ET.tostring(n)for n in old.iter('note')]
        assert [e for i,e in enumerate(analyze(music)[1])if i not in added]==analyze(base)[1]
        restore=copy.deepcopy(mr)
        for r in ma['insertions']:
            p=r['proposal'];m=restore.findall('part')[p['part']-1].findall('measure')[p['measure']-1];at=p['forward_child_index'];n=list(m)[at];f=ET.fromstring(p['forward_xml']);f.tail=n.tail;m.remove(n);m.insert(at,f)
            assert p['source_clef']['accepted']and p['source_pitch']['residual']<=.3
            assert p['source_value']['actual_source_pixels']and p['local_detector_hits']and not p['reference_used']
        assert canonical(restore)==canonical(old)
        beam=ROUND/'beam-candidates-v1'/folder/'candidate.musicxml';ba=load(beam.with_name('audit.json'));br=ET.parse(beam).getroot()
        assert canonical(reverse_note_edits(br,ba['beam_edits']))==canonical(mr)
        assert analyze(beam)==analyze(music)
        one=ROUND/'final-candidates-v1'/folder/'candidate.musicxml';la=load(one.with_name('audit.json'));lr=ET.parse(one).getroot();restore=copy.deepcopy(lr);ids={r['id']for r in la['additions']}
        for n in restore.iter('note'):
            for l in n.findall('lyric'):
                if l.get('id')in ids:n.remove(l)
        assert canonical(restore)==canonical(br)and analyze(one)==analyze(beam)
        for p in la['inputs']:assert sha(p['path'])==p['sha256']
        file=Path(page['candidate']);fa=load(file.with_name('audit.json'));fr=ET.parse(file).getroot()
        assert sha(file)==page['candidate_sha256']==fa['candidate_sha256']
        assert canonical(reverse_note_edits(fr,fa['notation_edits']))==canonical(lr)
        validator.assertValid(etree.parse(str(file)))
        render=rendered[page['work'],page['page']];assert render['loaded']and sha(file)==render['source_candidate_sha256']
        for f in render['files']:assert sha(f['path'])==f['sha256']
        inserted+=len(added);newlyrics+=len(ids);beamed+=len(ba['beam_edits']);slurs+=len(fa['proposals'])
        pages.append({'work':page['work'],'page':page['page'],'pitched_nodes':len(list(fr.iter('pitch'))),'lyric_nodes':len(list(fr.iter('lyric'))),'schema_valid':True,'all_transformations_independently_reversed':True})
    assert len(pages)==28 and inserted==7 and newlyrics==1 and slurs==1 and beamed==13
    assert sum(p['pitched_nodes']for p in pages)==7179 and sum(p['lyric_nodes']for p in pages)==1210
    controls={}
    for name in ['beamed-controls-v2','beamed-export-controls-v1','beam-repair-controls-v2','recovered-lyric-controls-v2','restored-slur-controls-v2']:
        r=load(ROUND/name/'results.json');assert r['all_passed'];controls[name]=len(r['checks'])
    lyric=load(ROUND/'lyric-evaluation-v1.json');assert [lyric[k]['edits']for k in ['known45','expanded132','additional86','changed_vocal_bars']]==[0,1,0,0]
    midi=load(ROUND/'complete-bar-import-midi-v2/results.json');assert midi['all_xml_import_and_actual_midi_equal']and midi['complete_voice_bars']==7 and midi['source_events']==57 and midi['pitched_events']==55
    result={'date':'2026-11-25','pages':pages,'preserved_manifests':preserved,'preserved_unique_files':len(unique),'original4_pdfs_unchanged':True,'old292_owning_inputs_unchanged':True,
        'new_source_note_insertions':inserted,'beam_node_edits':beamed,'source_tie_to_slur_repairs':slurs,'new_source_lyrics':newlyrics,'final_pitched_nodes':7179,'final_lyric_nodes':1210,
        'all_previous_written_pitch_duration_onset_voice_staff_and_lyric_content_preserved':True,'complete_voice_bars_verified':7,'source_events_verified':57,'pitched_events_verified':55,
        'actual_full_file_import_and_excerpt_midi_equal':True,'controls':controls,'rendered_pages':sum(r['rendered_pages']for r in rendered.values()),
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False}
    (ROUND/'checkpoint-verification-v2.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['pages','preserved_manifests']},indent=2))
