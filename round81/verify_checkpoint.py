"""Independently reverse chord slot recovery and chord-root beam placement."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round81'
sys.path[:0]=[str(ROOT/'round79'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from verify_checkpoint import canonical,reverse_note_edits
from run_checks import schema
from xml_events import analyze
from lxml import etree
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round79/checkpoint-files-v2.json',ROOT/'round80/checkpoint-files-v1.json',ROUND/'frozen-before-bar-transcription-v1.json']+list(ROUND.glob('*/frozen-inputs.json'))
    files={}
    for m in manifests:
        d=load(m);d=d if isinstance(d,list)else d['files']
        for r in d:
            if r['path']in files:assert files[r['path']]==r['sha256']
            files[r['path']]=r['sha256']
    for i,(file,h)in enumerate(files.items(),1):
        assert sha(file)==h,file
        if i%200==0:print('preserved',i,len(files),flush=True)
    rendered={(p['work'],p['page']):p for p in load(ROUND/'final-render-v2/results.json')['pages']};validator=schema();pages=[];added=chords=edits=0
    for page in load(ROUND/'final-candidates-v2/results.json')['pages']:
        folder=f"{page['work']}/page-{page['page']:02}";base=ROOT/'round80/final-candidates-v1'/folder/'candidate.musicxml';old=ET.parse(base).getroot()
        mf=ROUND/'music-recovery-v1'/folder/'candidate.musicxml';ma=load(mf.with_name('audit.json'));music=ET.parse(mf).getroot();newords={i for r in ma['insertions']for i in r['new_note_ordinals']}
        assert [ET.tostring(n)for i,n in enumerate(music.iter('note'))if i not in newords]==[ET.tostring(n)for n in old.iter('note')]
        assert [e for i,e in enumerate(analyze(mf)[1])if i not in newords]==analyze(base)[1]
        for r in ma['source_plan']['inputs']:assert sha(r['path'])==r['sha256']
        restore=copy.deepcopy(music);nodes=list(restore.iter('note'));parents={id(n):m for m in restore.iter()for n in m}
        for r in ma['insertions']:
            g=r['proposal'];group=[nodes[i]for i in r['new_note_ordinals']];m=parents[id(group[0])];at=list(m).index(group[0]);forward=ET.fromstring(g['forward_xml']);forward.tail=group[0].tail
            for n in group:m.remove(n)
            m.insert(at,forward)
            assert g['source_cluster']['accepted']and not g['source_cluster']['expected_pitch_or_body_count_used']
            assert len(g['bodies'])==len(r['new_note_ordinals'])and g['complete_local_detector_views']and g['independent_corroborating_tokens']and g['source_primary_beam_voice_links']
        assert canonical(restore)==canonical(old)
        final=Path(page['candidate']);fa=load(final.with_name('audit.json'));root=ET.parse(final).getroot();assert sha(final)==page['candidate_sha256']==fa['candidate_sha256']
        assert canonical(reverse_note_edits(root,fa['beam_edits']))==canonical(music)
        assert analyze(final)==analyze(mf)
        nn=list(root.iter('note'))
        assert all(nn[e['ordinal']].find('chord')is None for e in fa['beam_edits'])
        validator.assertValid(etree.parse(str(final)))
        render=rendered[page['work'],page['page']];assert render['loaded']and render['source_candidate_sha256']==sha(final)
        for r in render['files']:assert sha(r['path'])==r['sha256']
        added+=len(newords);chords+=len(ma['insertions']);edits+=len(fa['beam_edits'])
        pages.append({'work':page['work'],'page':page['page'],'pitched_nodes':len(list(root.iter('pitch'))),'lyric_nodes':len(list(root.iter('lyric'))),'schema_valid':True,'all_previous_notes_events_and_lyrics_preserved_except_proved_beams':True})
    assert len(pages)==28 and added==2 and chords==1 and edits==2
    assert sum(p['pitched_nodes']for p in pages)==7182 and sum(p['lyric_nodes']for p in pages)==1210
    controls={}
    for name in ['chord-gap-controls-v2','chord-export-controls-v1','chord-beams-controls-v2','chord-owner-controls-v1']:
        d=load(ROUND/name/'results.json');assert d['all_passed'];controls[name]=len(d['checks'])
    actual=load(ROUND/'source-bars-import-midi-v3/results.json');assert actual['complete_voice_bars']==9 and actual['source_events']==73 and actual['pitched_events']==70 and actual['all_xml_import_and_actual_midi_equal']
    diagnostic=load(ROUND/'native-jiewo-p5-suppression-trace-v1.json');assert diagnostic['owning_writer_replay_exact']
    prototype=load(ROUND/'faint-stem-controls-v2/results.json');assert prototype['all_passed']
    result={'date':'2026-11-25','pages':pages,'preserved_files':len(files),'old292_owning_inputs_unchanged':True,'previous_checkpoints_unchanged':True,'new_source_chords':chords,'new_source_pitched_notes':added,'source_beam_node_edits':edits,
        'final_pitched_nodes':7182,'final_lyric_nodes':1210,'previous_pitch_onset_duration_voice_staff_and_lyrics_exact':True,'source_beams_on_first_chord_nodes':True,
        'actual_source_control_voice_bars':9,'source_control_written_events':73,'source_control_pitched_notes':70,'actual_full_file_import_and_excerpt_midi_equal':True,'controls':controls,
        'faint_stem_prototype_checks':len(prototype['checks']),'faint_stem_prototype_integrated_into_candidates':False,'remaining_native_chord_flag_drop_trace_exact':True,
        'rendered_pages':sum(r['rendered_pages']for r in rendered.values()),'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False}
    (ROUND/'checkpoint-verification-v2.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
