"""Evaluation only: full exports, source retention, vocals, old recoveries and piano."""
import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
from evaluate_piano import evaluate as piano
sys.path.insert(0,str(ROOT/'round100'))
from evaluate import events,signature
sys.path.insert(0,str(ROOT/'round103'))
from evaluate_results import identities,source_delta,verify,vocal,schema,load
from evaluate_old import REFERENCE
sys.path.insert(0,str(ROOT/'round104'))
from evaluate_midi import check as midi
sys.path.insert(0,str(ROOT/'round105'))
from evaluate_midi_pitches import check as midi_pitches


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases',type=Path,required=True);p.add_argument('--exports',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.exists()
    cases=load(a.cases/'results.json');exports=load(a.exports/'results.json')
    assert len(cases)==len(exports)==38 and all(r['exit_code']==0 for r in exports)
    stable=load(ROOT/'round101/cohort38-v2/results.json')['pages'];validator=schema()
    previous={(r['work'],r['page']):Path(r['candidate'])for r in stable}
    for manifest in ['round103/old-full-exports-v1/results.json','round105/full-exports-v1/results.json']:
        previous.update({(r['work'],r['page']):Path(r['candidate'])for r in load(ROOT/manifest)})
    reference=load(ROOT/'round100/evaluation-only/vocal-reference-v2.json')
    spans=load(ROOT/'round100/evaluation-only/vocal-spans-reference-v1.json')
    clean_reference=load(ROOT/'round106/evaluation-only/clean-exercises-source-v2.json')['works']
    checked=[];pages=[];vocals=[];new_piano=None;clefs=[];clean=[]
    expected_old=REFERENCE+[
        ('yingshanhong',2,2,'D4','1/4','3/4'),
        ('new-clean-2-4',1,0,'B(-1)4','1/4','3/4')]
    old_clefs=load(ROOT/'round105/pitch-evaluation-final-v1.json')['pages']
    old_additions=load(ROOT/'round103/old-full-evaluation-v1.json')['source_checked_added_notes']
    for row in exports:
        key=(row['work'],row['page']);case=next(c for c in cases if(c['work'],c['page'])==key)
        native=load(Path(case['native_case'])/'layout.json');fused=load(Path(case['fused_case'])/'layout.json')
        nt=load(Path(case['native_case'])/'source.reading.json')['tokens']
        ft=load(Path(case['fused_case'])/'source.reading.json')['tokens']
        assert fused['syms'][:len(native['syms'])]==native['syms']
        assert all(ft[k]==v for k,v in nt.items())
        candidate=Path(row['candidate']);root,audit,mei=verify(candidate,validator)
        before=Path(next(p['candidate']for p in stable if(p['work'],p['page'])==key))
        delta=source_delta(before,candidate);assert not delta['missing_original_source_ids']
        found=identities(candidate)
        if key[0]in clean_reference:
            actual=events(root.find('part'));expected=clean_reference[key[0]]
            assert [[signature(n)for n in m]for m in actual]==[[signature(n)for n in m]for m in expected]
            clean.append(dict(work=key[0],page=key[1],exact_notes=sum(map(len,actual)),all_measures_pitch_onset_duration_exact=True))
        if row['work']!='manjianghong-c':
            wanted=[e for e in expected_old if e[:2]==key]
            additions=[(source,n)for source,notes in found.items()if source[0]>=len(native['syms'])for n in notes]
            assert len(additions)==len(wanted),(key,additions,wanted)
            for _,_,staff,pitch,duration,onset in wanted:
                matches=[(s,n)for s,n in additions if(s[1],n['pitch'],n['duration'],n['onset'])==(staff,pitch,duration,onset)]
                assert len(matches)==1,(key,staff,pitch,duration,onset,additions)
                prior=next((r for r in old_additions if(r['work'],r['page'],r['source_staff'],r['pitch'],r['duration'],r['onset'])
                    ==(key[0],key[1],staff,pitch,duration,onset)),None)
                if prior:assert matches[0][1]['lyric']==prior['lyric']
                checked.append(dict(work=key[0],page=key[1],source=list(matches[0][0]),**matches[0][1]))
        else:
            result=vocal(candidate,key[1],reference,spans,validator)
            result['midi']=midi(candidate,key[1],reference,spans)
            assert not result['pitch_onset_duration_failures'] and not result['lyric_binding_errors']
            assert result['lyric_text_exact'] and result['imported_lyric_text_exact']
            assert result['matched_slurs']==result['expected_slurs']
            first,last=reference['page_measures'][key[1]-1];wanted_ties=[]
            for tie in spans['ties']:
                for kind in ['start','stop']:
                    number=tie[f'{kind}_measure']
                    if first<=number<=last:
                        wanted_ties.append(dict(measure=number,onset=tie[f'{kind}_onset'],pitch=tie['pitch'],type=kind))
            assert result['actual_ties']==wanted_ties
            assert not result['vocal_false_dynamics']
            assert not result['midi']['missing_or_ambiguous_attacks'] and result['midi']['unexpected_attacks']==0
            assert result['midi']['source_tie_stop_not_rearticulated']
            vocals.append(result)
            if key[1]==3:
                new_piano=piano(candidate,load(ROOT/'round106/evaluation-only/piano-bars18-19-source-v1.json'))
        prior=next((r for r in old_clefs if(r['work'],r['page'])==key),None)
        if prior:
            # Appended IDs differ across experiments; bind their retained source boxes.
            previous_layout=load(ROOT/f'round105/cases38-v1/{key[0]}/page-{key[1]:02}/layout.json')
            changes=[]
            for change in prior['changes']:
                index,staff=change['source'];old=previous_layout['syms'][index];cx=(old['box'][0]+old['box'][2])/2;cy=(old['box'][1]+old['box'][3])/2
                unit=native['staves'][staff]['sp']
                options=[s for s in fused['syms']if s.get('staff')==staff and s['cls'].startswith('note_')
                    and abs((s['box'][0]+s['box'][2])/2-cx)<.5*unit and abs((s['box'][1]+s['box'][3])/2-cy)<.5*unit]
                assert len(options)==1,(key,change,options)
                source=[options[0]['i'],staff];notes=found[tuple(source)]
                assert len(notes)==1 and notes[0]['pitch']==change['after_pitch'],(key,source,notes,change)
                changes.append(dict(source=source,after_pitch=change['after_pitch']))
            clefs.append(dict(work=key[0],page=key[1],controls=midi_pitches(candidate,changes)))
        pages.append(dict(work=key[0],page=key[1],candidate=str(candidate),
            native_symbols_and_tokens_preserved=True,missing_native_source_ids=delta['missing_original_source_ids'],
            changed_native_events=delta['changed_original_source_ids'],new_source_ids=delta['new_source_ids'],
            previous_experiment_xml_bytes_equal=previous[key].read_bytes()==candidate.read_bytes(),
            schema_valid=True,imported_clefs_present=True,source_delta_is_accuracy_claim=False))
        print(key,'source retained; changed existing events',len(delta['changed_original_source_ids']),flush=True)
    assert len(checked)==11 and len(vocals)==6 and sum(len(c['controls'])for c in clefs)==17
    assert len(clean)==2 and sum(c['exact_notes']for c in clean)==48
    result=dict(pages=pages,vocals=vocals,source_checked_old_additions=checked,clef_midi_controls=clefs,piano=new_piano,clean_exercises=clean,
        manual_reference_used_only_for_evaluation=True,blind_evaluation=False,
        whole_score_accuracy_verified=False,general_goal_complete=False)
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')


if __name__=='__main__':main()
