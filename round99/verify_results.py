"""Verify preserved source identities and actual restored whole-note events."""
import argparse
import base64
import copy
import io
import json
import sys
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as E

import mido
import verovio
from lxml import etree
from whole_export import prepare,clock
from native_music import ROOT,sha
sys.path[:0]=[str(ROOT/'round9'),str(ROOT/'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes

NS={'m':'http://www.music-encoding.org/ns/mei'}
XMLID='{http://www.w3.org/XML/1998/namespace}id'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def excerpt(root,part_number,measure_number,out,name,expected):
    part=root.findall('part')[part_number-1]
    effective={}
    for measure in part.findall('measure')[:measure_number]:
        for attrs in measure.findall('attributes'):
            for node in attrs:
                if node.tag in ['divisions','key','time','clef']:
                    effective[node.tag]=copy.deepcopy(node)
    score=E.Element('score-partwise',version='4.0')
    listing=E.SubElement(score,'part-list');sp=E.SubElement(listing,'score-part',id='P1')
    E.SubElement(sp,'part-name').text='Source whole control'
    p=E.SubElement(score,'part',id='P1');measure=E.SubElement(p,'measure',number='1')
    attrs=E.SubElement(measure,'attributes')
    for tag in ['divisions','key','time','clef']:
        if tag in effective:attrs.append(effective[tag])
    originals=part.findall('measure')[measure_number-1].findall('note')
    assert len(originals)==2
    for node in originals:
        note=copy.deepcopy(node)
        # A single-bar written-onset/value control cannot include open ties,
        # slurs or lyrics whose partners are outside the extracted bar.
        for child in list(note):
            if child.tag in ['tie','notations','lyric']:note.remove(child)
        measure.append(note)
    path=out/f'{name}-written-bar.musicxml'
    E.ElementTree(score).write(path,encoding='utf-8',xml_declaration=True)
    toolkit=verovio.toolkit();toolkit.setOptions({'inputFrom':'musicxml'})
    assert toolkit.loadFile(str(path))
    imported=E.fromstring(toolkit.getMEI())
    chords=imported.findall('.//m:chord',NS)
    assert len(chords)==1 and chords[0].get('dur')=='1' and chords[0].get('dots')is None
    assert len(chords[0].findall('m:note',NS))==2
    binary=base64.b64decode(toolkit.renderToMIDI())
    (out/f'{name}-written-bar.mid').write_bytes(binary)
    midi=mido.MidiFile(file=io.BytesIO(binary));onsets=[];offsets=[]
    for track in midi.tracks:
        tick=0
        for event in track:
            tick+=event.time
            if event.type=='note_on'and event.velocity:onsets.append((F(tick,midi.ticks_per_beat),event.note))
            if event.type=='note_off'or event.type=='note_on'and not event.velocity:offsets.append((F(tick,midi.ticks_per_beat),event.note))
    assert sorted(onsets)==[(F(0),p)for p in expected],(name,onsets)
    # This renderer emits note-off one MIDI tick before the written end.
    # Assert the observed separation exactly; do not misreport it as4quarters.
    assert sorted(offsets)==[(F(4)-F(1,midi.ticks_per_beat),p)for p in expected],(name,offsets)
    return dict(name=name,complete_selected_written_voice_bar=True,
        midi_onsets=[[str(t),p]for t,p in sorted(onsets)],midi_offsets=[[str(t),p]for t,p in sorted(offsets)],
        expected_midi_pitches=expected,written_quarters=4,span_marks_removed_for_isolated_bar=True,
        actual_imported_whole_chord_duration=True,midi_ticks_per_quarter=midi.ticks_per_beat,
        actual_midi_noteoffs_one_tick_before_written_end=True,
        full_page_global_timing_and_ties_verified=False)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(exist_ok=False)
    cohort=load(ROOT/'round99/current-exports32-v1/results.json')
    assert len(cohort['pages'])==32
    validator=schema();imports=[];local=[];changed=unchanged=pitches=lyrics=new=0
    for page in cohort['pages']:
        path=Path(page['candidate']);audit=load(path.with_name('audit.json'))
        assert sha(path)==page['candidate_sha256']
        assert all(sha(p['path'])==p['sha256']for p in audit['inputs'])
        assert validator.validate(etree.parse(str(path))),list(validator.error_log)
        geometry=Path(audit['geometry_dir'])/'segmentation.json'
        root=E.parse(path).getroot();before=E.parse(page['source']).getroot()
        replay,now=prepare(audit['case'],page['source'],geometry)
        assert E.tostring(replay)==E.tostring(root)
        assert [n['identity']for n in now['new_notes']]==[n['identity']for n in audit['new_notes']]
        repeated,again=prepare(audit['case'],path,geometry)
        assert E.tostring(repeated)==E.tostring(root)and again['new_notes']==[]
        old_lyrics=[E.tostring(n)for n in before.findall('.//lyric')]
        assert old_lyrics==[E.tostring(n)for n in root.findall('.//lyric')]
        indices={n['ordinal']for n in audit['new_notes']}
        retained=[n for i,n in enumerate(root.findall('.//note'))if i not in indices]
        assert [E.tostring(n)for n in retained]==[E.tostring(n)for n in before.findall('.//note')]
        if audit['new_notes']:
            assert sorted(l['old_ordinal']for l in audit['lineage']if l['old_ordinal']is not None)==list(range(len(retained)))
        restore=copy.deepcopy(root)
        for change in audit['changes']:
            p=restore.findall('part')[change['part']-1];m=p.findall('measure')[change['measure']-1]
            at=list(p).index(m);p.remove(m);p.insert(at,E.fromstring(change['old_measure_xml']))
        assert clock.canonical(restore)==clock.canonical(before)
        diagnostic=copy.deepcopy(root)
        for note in audit['new_notes']:
            diagnostic.findall('.//note')[note['ordinal']].set('id',f'whole99-{note["ordinal"]}')
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
        assert tk.loadData(E.tostring(diagnostic,encoding='unicode'))
        mei=E.fromstring(tk.getMEI())
        assert all(d.find('m:clef',NS)is not None for d in mei.findall('.//m:staffDef',NS))
        for note in audit['new_notes']:
            imported=[n for n in mei.findall('.//m:note',NS)if n.get(XMLID)==f'whole99-{note["ordinal"]}']
            assert len(imported)==1
            expected=root.findall('.//note')[note['ordinal']]
            n=imported[0]
            assert (n.get('pname'),n.get('oct'))==(expected.findtext('pitch/step').lower(),expected.findtext('pitch/octave'))
            assert n.get('accid.ges')=='f'or n.find('m:accid[@accid="f"]',NS)is not None,E.tostring(n)
            parents={child:parent for parent in mei.iter()for child in parent}
            assert parents[n].tag=='{'+NS['m']+'}chord'
            imports.append(dict(work=page['work'],page=page['page'],ordinal=note['ordinal'],
                identity=note['identity'],actual_pitch=expected.findtext('pitch/step')+'b'+expected.findtext('pitch/octave'),
                actual_imported_whole_chord_member=True))
        if audit['changes']:
            changed+=len(audit['changes'])
            (out/f'{page["work"]}-p{page["page"]}-after.png').write_bytes(svg_to_bytes(
                svg_path=str(path.with_name('layout-01.svg')),width=1400,background='white',font_family='Microsoft YaHei'))
            (out/f'{page["work"]}-p{page["page"]}-actual.mei').write_text(tk.getMEI(),encoding='utf-8')
            for c in audit['changes']:
                expected=[59,61]if page['page']==5 else[71,73]
                local.append(excerpt(root,c['part'],c['measure'],out,
                    f'{page["work"]}-p{page["page"]}-part{c["part"]}-m{c["measure"]}',expected))
        else:
            assert path.read_bytes()==Path(page['source']).read_bytes();unchanged+=1
        pitches+=len(root.findall('.//pitch'));lyrics+=len(root.findall('.//lyric'));new+=len(audit['new_notes'])
        print(json.dumps(dict(work=page['work'],page=page['page'],new_notes=len(audit['new_notes']),verified=True)),flush=True)
    assert (changed,unchanged,pitches,lyrics,new)==(3,30,7546,1171,3)
    fresh_records=[]
    for page_number,expected_new in [(5,2),(7,1)]:
        fresh=ROOT/f'round99/fresh-jiewo-p{page_number}-v1/export'
        fresh_audit=load(fresh/'audit.json')
        assert len(fresh_audit['new_notes'])==expected_new
        actual=[n['identity']for n in fresh_audit['new_notes']]
        original=[n['identity']for p in cohort['pages']if(p['work'],p['page'])==('jiewo',page_number)for n in p['new_notes']]
        assert actual==original
        replay,_=prepare(fresh_audit['case'],fresh_audit['base_candidate'],Path(fresh_audit['geometry_dir'])/'segmentation.json')
        assert E.tostring(replay)==E.tostring(E.parse(fresh/'candidate.musicxml').getroot())
        ga=load(Path(fresh_audit['geometry_dir'])/'geometry-audit.json')
        assert ga['historical_geometry_or_candidates_used']is False
        source_rows=load(fresh_audit['rows'])['source_interval_binding']['source_rows']
        assert load(source_rows)['historical_ocr_rows_or_candidates_used']is False
        fresh_records.append(dict(page=page_number,new_source_notes=expected_new,reproduces_same_source_identities=True))
    oldseal=load(ROOT/'round98/checkpoint-files-v1.json')
    assert all(sha(x['path'])==x['sha256']for x in oldseal)
    result=dict(date='2026-11-28',pages=32,changed_measures=changed,unchanged_xml_bytes=unchanged,
        new_source_notes=new,pitched_nodes=pitches,lyric_nodes=lyrics,
        all_old_notes_and_lyrics_exact=True,all32_replay_idempotence_schema_imported_clefs_pass=True,
        new_note_actual_imports=imports,local_written_bar_midi_controls=local,
        fresh_original_images=fresh_records,old_round98_sealed_files_unchanged=len(oldseal),
        whole_score_accuracy_verified=False,full_lyric_accuracy_verified=False,
        full_page_global_timing_and_ties_verified=False,general_goal_complete=False)
    (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k not in ['new_note_actual_imports','local_written_bar_midi_controls']}),flush=True)

if __name__=='__main__':main()
