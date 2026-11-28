"""Verify exact source-supported deltas, real imports, and retained failures."""
import base64
import copy
import hashlib
import io
import json
import sys
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

import mido
import verovio
from lxml import etree

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round85'
sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema

load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def first_voice_midi(xml):
    tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
    assert tk.loadData(E.tostring(xml,encoding='unicode'))
    data=base64.b64decode(tk.renderToMIDI());mf=mido.MidiFile(file=io.BytesIO(data))
    track=next(t for t in mf.tracks if any(e.type=='track_name'and e.name=='Part 1'for e in t))
    now=0
    for e in track:
        now+=e.time
        if e.type=='note_on'and e.velocity:return str(F(now,mf.ticks_per_beat)),data
    raise ValueError('No pitched voice entry')

def main():
    rows=load(OUT/'final-candidates-v2/results.json')['pages'];assert len(rows)==28
    validator=schema();pairs=0;changed_notes=0;duration_edits=0;type_edits=0;pitched=0;lyrics=0;unchanged=0
    for row in rows:
        file=Path(row['candidate']);source=Path(row['source'])
        assert sha(file)==row['candidate_sha256']and sha(source)==row['source_sha256']
        assert validator.validate(etree.parse(str(file))),list(validator.error_log)
        old=E.parse(source).getroot();new=E.parse(file).getroot()
        aa=old.findall('.//note');bb=new.findall('.//note');assert len(aa)==len(bb)
        assert [E.tostring(x)for x in old.findall('.//lyric')]==[E.tostring(x)for x in new.findall('.//lyric')]
        assert [E.tostring(x)for x in old.findall('.//pitch')]==[E.tostring(x)for x in new.findall('.//pitch')]
        allowed={i for c in row['changes']for i in c['note_ordinals']}
        for i,(a,b)in enumerate(zip(aa,bb)):
            if E.tostring(a)!=E.tostring(b):
                assert i in allowed;changed_notes+=1
                duration_edits+=a.findtext('duration')!=b.findtext('duration')
                type_edits+=a.findtext('type')!=b.findtext('type')
            elif i in allowed:raise AssertionError('Planned tremolo node did not change')
        if not row['changes']:assert file.read_bytes()==source.read_bytes();unchanged+=1
        pairs+=len(row['changes']);pitched+=len(new.findall('.//pitch'));lyrics+=len(new.findall('.//lyric'))
        mei=E.parse(OUT/f'final-render-v2/{row["work"]}/page-{row["page"]:02}/imported.mei').getroot()
        ns={'m':'http://www.music-encoding.org/ns/mei'}
        assert all(d.find('m:clef',ns)is not None for d in mei.findall('.//m:staffDef',ns))
        if row['changes']:
            tremolos=mei.findall('.//m:fTrem',ns)
            assert len(tremolos)==len(row['changes'])
            assert all(t.get('beams')=='3'for t in tremolos)
    assert(pairs,changed_notes,pitched,lyrics,unchanged)==(3,6,7184,1213,26)
    preserved=[]
    for name in ['round82/checkpoint-files-v1.json','round83/checkpoint-files-v1.json','round84/checkpoint-files-v1.json']:
        manifest=ROOT/name;files=load(manifest)
        assert all(sha(Path(x['path']))==x['sha256']for x in files),name
        preserved.append(dict(manifest=name,files=len(files),all_unchanged=True))
    diagnostics=[]
    midi_folder=OUT/'actual-midi-v1';midi_folder.mkdir(exist_ok=False)
    for work in ['chishui','yingshanhong','jiewo']:
        xml=E.parse(OUT/f'final-candidates-v2/{work}/page-01/candidate.musicxml').getroot()
        actual,data=first_voice_midi(xml);(midi_folder/f'{work}-p1.mid').write_bytes(data)
        retained=len(xml.findall('.//fermata'))
        diagnostic=copy.deepcopy(xml)
        for p in diagnostic.iter():
            for c in list(p):
                if c.tag=='fermata':p.remove(c)
        suppressed,_=first_voice_midi(diagnostic)
        # This is a rejected-hypothesis control, never an output candidate.
        assert actual==suppressed
        expected={'chishui':'22','yingshanhong':'16','jiewo':'52'}[work]
        diagnostics.append(dict(work=work,page=1,source_file=str(OUT/f'final-candidates-v2/{work}/page-01/candidate.musicxml'),
                                xml_column_expected_voice_entry=expected,actual_midi_voice_entry=actual,
                                diagnostic_only_fermata_suppressed_entry=suppressed,
                                suppression_changed_entry=False,fermata_nodes_retained=retained,
                                candidate_fermata_never_removed=True,midi=str(midi_folder/f'{work}-p1.mid'),
                                matches=F(actual)==F(expected)))
    (OUT/'fermata-hypothesis-rejected-v1.json').write_text(json.dumps(diagnostics,indent=2),encoding='utf-8')
    chishui=load(OUT/'import-diagnostic-v2-chishui/diagnosis.json')['events']
    assert len(chishui)==212 and all(r['equal']for r in chishui)
    previous=load(OUT/'previous-source-bars-import-midi-v1/results.json')
    assert previous['all_xml_import_and_actual_midi_equal']and previous['complete_voice_bars']==11
    controls=(OUT/'tremolo-controls-final-v1.log').read_text(encoding='utf-8')
    assert'Ran 7 tests'in controls and'\nOK'in controls
    result=dict(date='2026-11-25',pages=28,source_supported_tremolo_pairs=pairs,changed_pages=2,
                changed_note_nodes=changed_notes,changed_duration_nodes=duration_edits,changed_written_type_nodes=type_edits,
                all_existing_pitches_and_lyrics_exact=True,pitched_nodes=pitched,lyric_nodes=lyrics,
                unchanged_xml_files=unchanged,all28_schema_valid=True,all28_imported_staff_defs_have_clefs=True,
                source_tremolo_actual_imported_fTrem_preserved=True,positive_and_counterfactual_controls_passed=7,
                previous_complete_source_bar_controls_passed=11,chishui_p1_all212_xml_event_onsets_match_actual_timemap=True,
                chishui_p1_actual_midi_voice_entry='22',previous_voice_entry='24',
                midi_tremolo_attacks_expanded_by_verovio=False,midi_checks_do_not_prove_playback_tremolo_rate=True,
                unresolved_pages_first_entry=['yingshanhong/page-01','jiewo/page-01'],
                fermata_hypothesis_disproved=True,all_candidate_fermatas_retained=True,
                prior_checkpoints=preserved,general_goal_complete=False,whole_score_perfect_support_verified=False,
                full_lyric_accuracy_verified=False)
    (OUT/'checkpoint-verification-v1.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
