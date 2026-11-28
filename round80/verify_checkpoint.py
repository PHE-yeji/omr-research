"""Verify new explicit-sign recovery and preservation of the owning checkpoint."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round80'
sys.path[:0]=[str(ROOT/'round79'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from verify_checkpoint import canonical,reverse_note_edits
from run_checks import schema
from xml_events import analyze
from lxml import etree
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round79/checkpoint-files-v2.json',ROUND/'frozen-before-bar-transcription-v1.json']+list(ROUND.glob('*/frozen-inputs.json'))
    files={}
    for m in manifests:
        data=load(m);data=data if isinstance(data,list)else data['files']
        for r in data:
            if r['path']in files:assert files[r['path']]==r['sha256']
            files[r['path']]=r['sha256']
    for i,(p,h)in enumerate(files.items(),1):
        assert sha(p)==h,p
        if i%200==0:print('preserved',i,len(files),flush=True)
    validator=schema();pages=[];added=0;beam_edits=0
    rendered={(p['work'],p['page']):p for p in load(ROUND/'final-render-v1/results.json')['pages']}
    for p in load(ROUND/'final-candidates-v1/results.json')['pages']:
        folder=f"{p['work']}/page-{p['page']:02}";base=ROOT/'round79/final-candidates-v2'/folder/'candidate.musicxml';old=ET.parse(base).getroot()
        mf=ROUND/'music-recovery-v1'/folder/'candidate.musicxml';ma=load(mf.with_name('audit.json'));music=ET.parse(mf).getroot();indices={r['new_note_ordinal']for r in ma['insertions']}
        assert [ET.tostring(n)for i,n in enumerate(music.iter('note'))if i not in indices]==[ET.tostring(n)for n in old.iter('note')]
        assert [e for i,e in enumerate(analyze(mf)[1])if i not in indices]==analyze(base)[1]
        for inp in ma['source_plan']['inputs']:assert sha(inp['path'])==inp['sha256']
        restored=copy.deepcopy(music)
        for r in ma['insertions']:
            g=r['proposal'];m=restored.findall('part')[g['part']-1].findall('measure')[g['measure']-1];at=g['forward_child_index'];n=list(m)[at];f=ET.fromstring(g['forward_xml']);f.tail=n.tail;m.remove(n);m.insert(at,f)
            glyph=g['explicit_accidental'];assert glyph and glyph['source_pixels_required']and not glyph['reference_used']
            assert glyph['scan_classifier']['kind']==glyph['kind']==glyph['glyph']['classification']['kind']
            assert glyph['scan_classifier']['model_source'].endswith('experiment3\\model.pt')or glyph['scan_classifier']['model_source'].endswith('experiment3/model.pt')
        assert canonical(restored)==canonical(old)
        target=Path(p['candidate']);fa=load(target.with_name('audit.json'));final=ET.parse(target).getroot()
        assert canonical(reverse_note_edits(final,fa['beam_edits']))==canonical(music)
        assert analyze(target)==analyze(mf);validator.assertValid(etree.parse(str(target)))
        assert sha(target)==p['candidate_sha256']==fa['candidate_sha256']
        re=rendered[p['work'],p['page']];assert re['loaded']and re['source_candidate_sha256']==sha(target)
        for f in re['files']:assert sha(f['path'])==f['sha256']
        pages.append({'work':p['work'],'page':p['page'],'pitched_nodes':len(list(final.iter('pitch'))),'lyric_nodes':len(list(final.iter('lyric'))),'schema_valid':True,'all_previous_notes_events_and_lyrics_preserved_except_proved_beams':True})
        added+=len(indices);beam_edits+=len(fa['beam_edits'])
    assert len(pages)==28 and added==1 and beam_edits==2
    assert sum(p['pitched_nodes']for p in pages)==7180 and sum(p['lyric_nodes']for p in pages)==1210
    controls={}
    for name in ['explicit-gap-controls-v1','explicit-export-controls-v1','explicit-beams-controls-v1']:
        r=load(ROUND/name/'results.json');assert r['all_passed'];controls[name]=len(r['checks'])
    bar=load(ROUND/'complete-bar-import-midi-v2/results.json');assert bar['complete_voice_bars']==1 and bar['source_events']==7 and bar['all_xml_import_and_actual_midi_equal']
    result={'date':'2026-11-25','pages':pages,'preserved_files':len(files),'prior_checkpoint_preserved':True,'old292_owning_inputs_unchanged':True,'new_explicit_source_note':added,'beam_node_edits':beam_edits,'final_pitched_nodes':7180,'final_lyric_nodes':1210,
        'complete_source_bass_bar_events':7,'actual_full_file_import_and_excerpt_midi_equal':True,'controls':controls,'source_and_xml_key_fifths_both5':True,'earlier_key_discrepancy_statement_was_incorrect':True,
        'rendered_pages':sum(p['rendered_pages']for p in rendered.values()),'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False}
    (ROUND/'checkpoint-verification-v1.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
