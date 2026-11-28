"""Independent all28 source delta reversal, OCR view maps and old evidence checks."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round82'
sys.path[:0]=[str(ROOT/'round79'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from verify_checkpoint import canonical
from run_checks import schema
from xml_events import analyze
from lxml import etree
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round79/checkpoint-files-v2.json',ROOT/'round80/checkpoint-files-v1.json',ROOT/'round81/checkpoint-files-v2.json',ROUND/'frozen-before-new-bar-transcription-v1.json']+list(ROUND.glob('*/frozen-inputs.json'))
    files={}
    for manifest in manifests:
        d=load(manifest);d=d if isinstance(d,list)else d['files']
        for r in d:
            if r['path']in files:assert files[r['path']]==r['sha256']
            files[r['path']]=r['sha256']
    for i,(p,h)in enumerate(files.items(),1):
        assert sha(p)==h,p
        if i%200==0:print('preserved',i,len(files),flush=True)
    for work in load(ROOT/'round72/source-inventory.json')['works']:assert sha(work['local_copy'])==work['sha256']
    native=load(ROUND/'native-replays-v1/results.json');assert len(native['pages'])==2
    for p in native['pages']:
        a=load(p['audit']);assert sha(p['audit'])==p['audit_sha256']and a['old_native_replay_exact']and a['all_other_native_measures_exact']and not a['removed_native_source_events']
        assert all(sha(r['path'])==r['sha256']for r in a['source_plan']['inputs'])
    validator=schema();pages=[];inserted=modified=chords=lyrics=0;changed_measures=0;changed_onsets=0;changed_chords=0
    rendered={(p['work'],p['page']):p for p in load(ROUND/'final-render-v1/results.json')['pages']}
    for page in load(ROUND/'final-candidates-v1/results.json')['pages']:
        folder=f"{page['work']}/page-{page['page']:02}";base=ROOT/'round81/final-candidates-v2'/folder/'candidate.musicxml';old=ET.parse(base).getroot();oldnodes=list(old.iter('note'));old_events=analyze(base)[1]
        music=ROUND/'music-candidates-v1'/folder/'candidate.musicxml';a=load(music.with_name('audit.json'));root=ET.parse(music).getroot();nodes=list(root.iter('note'));events=analyze(music)[1]
        assert sha(base)==a['base_candidate_sha256']and sha(music)==a['candidate_sha256']and len(nodes)==len(a['lineage'])
        changes={r['old_ordinal']:r for r in a['existing_event_changes']};newindices={r['new_ordinal']for r in a['new_notes']};seen=[]
        for i,r in enumerate(a['lineage']):
            assert r['new_ordinal']==i
            if r['old_ordinal']is None:
                assert i in newindices;continue
            oldi=r['old_ordinal'];seen.append(oldi);oldnode=oldnodes[oldi];newnode=nodes[i]
            delta={k for k in old_events[oldi]if old_events[oldi][k]!=events[i][k]}
            assert delta<={'onset','chord'}
            if delta:
                assert oldi in changes and changes[oldi]['old_event']==old_events[oldi]and changes[oldi]['new_event']==events[i]
                changed_onsets+='onset'in delta;changed_chords+='chord'in delta
            for left,right in [(copy.deepcopy(oldnode),copy.deepcopy(newnode))]:
                for n in [left,right]:
                    for c in list(n):
                        if c.tag in ['chord','stem','beam']:n.remove(c)
                assert canonical(left)==canonical(right)
        assert sorted(seen)==list(range(len(oldnodes)))
        restore=copy.deepcopy(root)
        for c in a['measure_changes']:
            part=restore.findall('part')[c['part']-1];m=part.findall('measure')[c['measure']-1];at=list(part).index(m);previous=ET.fromstring(c['old_measure_xml']);previous.tail=m.tail;part.remove(m);part.insert(at,previous)
        assert canonical(restore)==canonical(old)
        if a['new_geometry']:
            geo=a['new_geometry'];assert all(sha(r['path'])==r['sha256']for r in geo['inputs'])
            assert len(geo['new_note_proofs'])==len(newindices)
            for proof in geo['new_note_proofs']:
                assert proof['source_group']['source_cluster']['accepted']and proof['source_body']['source_value']['actual_source_pixels']and proof['independent_source_tokens']and not proof['reference_used']
        final=Path(page['candidate']);fa=load(final.with_name('audit.json'));fr=ET.parse(final).getroot();assert sha(final)==fa['candidate_sha256']==page['candidate_sha256']
        assert analyze(final)==analyze(music)
        prior={l.get('id'):ET.tostring(l)for l in root.iter('lyric')};current={l.get('id'):ET.tostring(l)for l in fr.iter('lyric')};addedids={r['id']for r in fa['additions']}
        assert current.keys()-prior.keys()==addedids and all(current[k]==v for k,v in prior.items())
        restore=copy.deepcopy(fr)
        for n in restore.iter('note'):
            for l in n.findall('lyric'):
                if l.get('id')in addedids:n.remove(l)
        assert ET.tostring(restore)==ET.tostring(root)
        assert all(sha(r['path'])==r['sha256']for r in fa['inputs'])
        validator.assertValid(etree.parse(str(final)));re=rendered[page['work'],page['page']];assert re['loaded']and sha(final)==re['source_candidate_sha256']
        assert all(sha(r['path'])==r['sha256']for r in re['files'])
        inserted+=len(newindices);modified+=len(changes);lyrics+=len(addedids);changed_measures+=len(a['measure_changes'])
        pages.append({'work':page['work'],'page':page['page'],'pitched_nodes':len(list(fr.iter('pitch'))),'lyric_nodes':len(list(fr.iter('lyric'))),'source_recovered_notes':len(newindices),'source_changed_measures':len(a['measure_changes']),'new_lyrics':len(addedids),'schema_valid':True,'inverse_source_delta_exact':True})
    assert len(pages)==28 and inserted==2 and modified==4 and lyrics==3 and changed_measures==2 and changed_onsets==3 and changed_chords==2
    assert sum(p['pitched_nodes']for p in pages)==7184 and sum(p['lyric_nodes']for p in pages)==1213
    views=0
    for page in load(ROUND/'vacant-lyric-rows-v1/results.json')['pages']:
        data=load(page['rows']);assert sha(page['rows'])==page['rows_sha256'];source=cv2.imread(data['source']['path']if'path'in data['source']else str(ROOT/f"round72/pages/{page['work']}/page-{page['page']:02}/source.png"),0)
        for r in data['source_isolated_rereads']:
            for v in r['views']:
                x0,y0,x1,y1=v['source_box'];pad=v['padding'];expected=cv2.copyMakeBorder(source[y0:y1,x0:x1],pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=255);actual=cv2.imread(v['view'],0)
                assert np.array_equal(expected,actual)
                assert np.array_equal(np.load(Path(v['view']).with_suffix('.npy')),np.asarray([x0,y0,x1,y1,pad]));views+=1
    controls={}
    for name in ['native-flags-controls-v2','native-replay-controls-v1','current-transfer-controls-v1','current-lyric-plan-controls-v2','isolated-lyric-controls-v3','final-lyrics-controls-v1']:
        d=load(ROUND/name/'results.json');assert d['all_passed'];controls[name]=len(d['checks'])
    bars=load(ROUND/'source-bars-import-midi-v1/results.json');assert bars['complete_voice_bars']==11 and bars['source_events']==93 and bars['pitched_events']==89 and bars['all_xml_import_and_actual_midi_equal']
    text=load(ROUND/'lyric-evaluation-v1.json');assert [text[k]['edits']for k in ['known45','expanded132','additional86','new_source_bar_lyrics']]==[0,1,0,0]
    result={'date':'2026-11-25','pages':pages,'preserved_files':len(files),'original4_pdfs_unchanged':True,'old292_owning_inputs_unchanged':True,'all_previous_checkpoints_unchanged':True,
        'source_chord_flag_groups':2,'new_source_notes':inserted,'source_changed_measures':changed_measures,'existing_changed_events':modified,'existing_note_onset_changes':changed_onsets,'existing_chord_status_changes':changed_chords,
        'previous_pitch_duration_voice_staff_expressions_and_lyric_nodes_preserved':True,'new_source_lyrics':lyrics,'final_pitched_nodes':7184,'final_lyric_nodes':1213,
        'actual_selected_source_voice_bars':11,'source_control_written_events':93,'source_control_pitched_notes':89,'actual_full_file_import_and_excerpt_midi_equal':True,'isolated_source_crop_views_verified':views,
        'ocr_views_correlated_not_calibrated_accuracy':True,'core_bounding_views_do_not_assert_full_glyph_pixel_retention':True,'controls':controls,'rendered_pages':sum(p['rendered_pages']for p in rendered.values()),
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False}
    (ROUND/'checkpoint-verification-v1.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
