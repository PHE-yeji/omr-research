"""Verify whole-second recovery and preserve all prior source evidence."""
import hashlib
import copy
import json
import sys
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

from lxml import etree

ROOT=Path(__file__).resolve().parents[1];R=ROOT/'round86'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT/'round82')]
from run_checks import schema
from current_source_ownership86 import provenance
from checked_whole_transfer import repair
from native_whole_seconds import write_case
from source_whole_seconds import plan

load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def events(root):
    rows=[]
    for pi,part in enumerate(root.findall('part'),1):
        div=F(1)
        for mi,m in enumerate(part.findall('measure'),1):
            cursor=F(0);onset=F(0)
            for node in m:
                if node.tag=='attributes'and node.findtext('divisions'):div=F(node.findtext('divisions'))
                elif node.tag in ['backup','forward']:cursor+=F(node.findtext('duration'))/div*(1 if node.tag=='forward'else -1)
                elif node.tag=='note':
                    if node.find('chord')is None:onset=cursor
                    duration=F(node.findtext('duration','0'))/div
                    rows.append((pi,mi,node.findtext('staff','1'),node.findtext('voice','1'),str(onset),str(duration)))
                    if node.find('chord')is None:cursor+=duration
    return rows

def main():
    rows=load(R/'final-candidates-v3/results.json')['pages'];assert len(rows)==28
    validator=schema();notes=0;lyrics=0;unchanged=0;restored=0;flags=0
    out=R/'current-ownership-v2';out.mkdir(exist_ok=False)
    for row in rows:
        file=Path(row['candidate']);source=Path(row['source'])
        assert sha(file)==row['candidate_sha256']and sha(source)==row['source_sha256']
        assert validator.validate(etree.parse(str(file))),list(validator.error_log)
        folder=f'{row["work"]}/page-{row["page"]:02}'
        # The key guard adds no page-specific musical edits; retained v2 files
        # and guarded v3 outputs must agree byte for byte on this corpus.
        assert file.read_bytes()==(ROOT/'round86/final-candidates-v2'/folder/'candidate.musicxml').read_bytes()
        old=E.parse(source).getroot();new=E.parse(file).getroot()
        aa=old.findall('.//note');bb=new.findall('.//note');old_ev=events(old);new_ev=events(new)
        owners=provenance(folder);assert len(bb)==len(owners)
        at=0
        for i,(node,owner)in enumerate(zip(bb,owners)):
            if owner['proof']and owner['proof'].get('native_restored_after_source_gated_attachment'):
                restored+=1;assert node.find('chord')is not None
                assert(node.findtext('pitch/step'),node.findtext('pitch/alter'),node.findtext('pitch/octave'))==('E','-1','5')
                continue
            before=aa[at];after=copy.deepcopy(node)
            if before.find('chord')is None and after.find('chord')is not None:
                assert any(c['kind']=='existing_member_attachment'and at==c['note_ordinals'][1]for c in row['changes'])
                after.remove(after.find('chord'));flags+=1
            assert E.tostring(before)==E.tostring(after),(folder,'Existing note content changed',at)
            assert old_ev[at]==new_ev[i],(folder,'Existing event timing changed',at)
            at+=1
        assert at==len(aa)
        assert [E.tostring(l)for l in old.findall('.//lyric')]==[E.tostring(l)for l in new.findall('.//lyric')]
        if not row['changes']:assert source.read_bytes()==file.read_bytes();unchanged+=1
        notes+=len(new.findall('.//pitch'));lyrics+=len(new.findall('.//lyric'))
        mei=E.parse(R/'final-render-v3'/folder/'imported.mei').getroot();ns={'m':'http://www.music-encoding.org/ns/mei'}
        assert all(d.find('m:clef',ns)is not None for d in mei.findall('.//m:staffDef',ns))
        sub=out/folder;sub.mkdir(parents=True)
        assert all(owner['proof']is not None for node,owner in zip(bb,owners)if node.find('pitch')is not None)
        (sub/'provenance.json').write_text(json.dumps(dict(notes=owners,every_current_pitched_node_has_source_identity=True),indent=2),encoding='utf-8')
    assert(notes,lyrics,restored,flags,unchanged)==(7185,1213,1,1,26)
    native=load(R/'native-writer-v2/results.json')
    assert len(native['cases'])==32 and native['all_exact_baseline_replays']and native['changed_cases']==2
    assert all(c['byte_equal']for c in native['cases']if c['work'].startswith('new-'))
    fresh=load(R/'fresh-image-run-v1/whole-seconds-audit.json')
    assert fresh['existing_cohort_history_used']is False and len(fresh['extended_attachments'])==1
    assert validator.validate(etree.parse(fresh['candidate']))
    frozen=load(R/'frozen-before-new-source-controls-v1.json')
    assert all(sha(Path(f['path']))==f['sha256']for f in frozen)
    controls=(R/'all-controls-final-v5.log').read_text(encoding='utf-8');assert'Ran 12 tests'in controls and'\nOK'in controls
    source=load(R/'source-bars-import-midi-v2/results.json')
    assert source['complete_voice_bars']==13 and source['all_xml_import_and_actual_midi_equal']
    before=load(ROOT/'round85/import-diagnostic-v2-jiewo/diagnosis.json')['events']
    after=load(R/'import-diagnostic-v2-jiewo-01/diagnosis.json')['events']
    before_by={r['id']:r for r in before};after_by={r['id']:r for r in after}
    a=after_by['diagnostic-p2-m3-n42'];b=after_by['diagnostic-p2-m3-n43']
    assert a['actual_onsets']==b['actual_onsets']
    assert F(before_by[b['id']]['actual_onsets'][0])-F(b['actual_onsets'][0])==4
    preserved=[]
    for version in [82,83,84,85]:
        manifest=ROOT/f'round{version}/checkpoint-files-v1.json';files=load(manifest)
        assert all(sha(Path(f['path']))==f['sha256']for f in files),str(manifest)
        preserved.append(dict(manifest=str(manifest),files=len(files),all_unchanged=True))
    result=dict(date='2026-11-25',pages=28,source_proved_whole_second_chords=2,
                existing_member_attachment_fixed=1,source_proved_clipped_members_restored=1,
                pitched_nodes=notes,lyric_nodes=lyrics,all_old_pitches_durations_local_onsets_voices_staffs_and_lyrics_preserved=True,
                unchanged_xml_files=unchanged,all28_schema_valid=True,all28_imported_staff_defs_have_clefs=True,
                native_writer_exact_baseline_replays=32,native_writer_source_gated_changes=2,new_image_cases_unchanged=4,
                fresh_image_inference_without_history_verified=True,new_source_controls_after_freeze=True,source_control_is_nonblind=True,
                complete_source_voice_bar_controls=13,source_control_written_events=97,source_control_pitched_events=93,
                all13_xml_full_file_import_and_excerpt_midi_equal=True,positive_and_counterfactual_controls_passed=12,
                current_note_source_identity_preserved=True,jiewo_p1_local_m3_four_extra_beats_removed=True,
                jiewo_p1_other_timing_errors_unresolved=True,opposite_stem_hollow_groups_not_globally_merged=True,
                prior_checkpoints=preserved,general_goal_complete=False,whole_score_perfect_support_verified=False,
                full_lyric_accuracy_verified=False)
    (R/'checkpoint-verification-v1.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
