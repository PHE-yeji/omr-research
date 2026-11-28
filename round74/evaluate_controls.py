"""Independent sampled controls, explicitly not four-score accuracy."""
import collections
import hashlib
import json
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT.parent/'optimal-omr/scripts')]
from evaluate_music_lanes import from_homr,from_copisteria,simplified,lcs
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def final_lane(control):
    _,meta=from_copisteria(control,'copisteria-first-v1')
    candidate=ROOT/f'round74/combined-candidates-v2/{control["work"]}/page-{control["page"]:02}/candidate.musicxml'
    first,last=meta['candidate_measure_indices']
    rows=[simplified(e,e['measure_index']-first+1)for e in analyze(candidate)[1]
          if e['part']==meta['candidate_part']and int(e['staff'])==meta['candidate_staff']
          and first<=e['measure_index']<=last]
    return rows,{'candidate':str(candidate),'sha256':sha(candidate),**meta}

def main():
    out=ROOT/'round74/control-evaluation-v2';out.mkdir(exist_ok=False)
    vocals=[]
    for c in load(ROOT/'round73/music-lane-reference-v2.json')['cases']:
        actual,meta=final_lane(c);expected=c['events']
        vocals.append({'work':c['work'],'page':c['page'],'expected':len(expected),
            'observed':len(actual),'matches':lcs(expected,actual),'full_equal':actual==expected,
            'reference_events':expected,'observed_events':actual,'source':meta})
    bass=load(ROOT/'round73/bass-lane-reference-v2.json')['cases'][0]
    actual,meta=final_lane(bass);actual=[e for e in actual if not e['rest']]
    bass_result={'expected':len(bass['events']),'observed':len(actual),
        'matches':lcs(bass['events'],actual),'full_equal':bass['events']==actual,
        'reference_events':bass['events'],'observed_events':actual}
    reference=load(ROOT/'round74/piano-two-bar-reference-v1.json')
    fields=['measure_index','step','alter','octave','onset','duration','staff','grace','rest']
    sig=lambda e:tuple(e[k]for k in fields)
    score=lambda ee:sum((collections.Counter(map(sig,ee))&collections.Counter(map(sig,reference['events']))).values())
    comparison=[]
    sources=[('homr',ROOT/'round72/homr-first-v1/jiewo/page-04/source.musicxml'),
        ('copisteria-first',ROOT/'round73/copisteria-first-v1/jiewo/page-04/source.musicxml'),
        ('actual-clef-pitch-only',ROOT/'round74/lyric-candidates-v1/jiewo/page-04/candidate.musicxml'),
        ('combined-final',ROOT/'round74/combined-candidates-v2/jiewo/page-04/candidate.musicxml')]
    for engine,file in sources:
        ee=[{k:(int(e[k])if k in ['alter','octave']else e[k])for k in fields}
            for e in analyze(file)[1]if e['part']==reference['part']
            and e['measure_index']in reference['local_measure_indices']and e['step']is not None]
        without_staff=lambda e:tuple(e[k]for k in fields if k!='staff')
        sound=sum((collections.Counter(map(without_staff,ee))&collections.Counter(map(without_staff,reference['events']))).values())
        comparison.append({'engine':engine,'expected':16,'observed':len(ee),
            'exact_pitch_clock_and_source_staff_matches':score(ee),
            'pitch_and_clock_matches_ignoring_staff_layout':sound,
            'full_equal':collections.Counter(map(sig,ee))==collections.Counter(map(sig,reference['events'])),
            'events':ee,'candidate':str(file),'candidate_sha256':sha(file)})
    # Independent MusicXML importer: inspect all16 notes of the same two bars.
    from music21 import converter
    target=sources[-1][1];music=converter.parse(str(target),forceSource=True)
    imported=[]
    for part in music.parts:
        if str(part.id)not in ['P5-Staff1','P5-Staff2']:continue
        staff=str(part.id)[-1]
        for mi in [3,4]:
            m=part.measure(mi)
            assert m is not None
            for node in m.recurse().notes:
                for pitch in node.pitches:
                    imported.append({'measure_index':mi,'step':pitch.step,
                        'alter':int(pitch.accidental.alter)if pitch.accidental else 0,
                        'octave':pitch.octave,'onset':str(F(node.getOffsetInHierarchy(m))),
                        'duration':str(F(node.duration.quarterLength)),
                        'staff':staff,'grace':node.duration.isGrace,'rest':False})
    import_equal=collections.Counter(map(sig,imported))==collections.Counter(map(sig,reference['events']))
    result={'vocal_lanes':vocals,'selected_bass_system':bass_result,
        'complete_two_bar_piano_comparison':comparison,
        'music21_import':{'all16_pitch_onset_duration_and_staff_fields_equal':import_equal,
                         'events':imported,'source_candidate_sha256':sha(target)},
        'control_cases_overlap_do_not_add_into_full_score_accuracy':True,
        'development_not_blind_holdout':True,'whole_score_perfect_support_verified':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'vocal_matches':sum(r['matches']for r in vocals),
        'vocal_expected':sum(r['expected']for r in vocals),'bass_matches':bass_result['matches'],
        'bass_expected':bass_result['expected'],'two_bar_results':[
            {k:r[k]for k in ['engine','expected','observed','exact_pitch_clock_and_source_staff_matches',
                             'pitch_and_clock_matches_ignoring_staff_layout']}for r in comparison],
        'music21_all16_fields_equal':import_equal},indent=2))
    assert all(r['full_equal']for r in vocals)and bass_result['full_equal']
    assert comparison[-1]['full_equal']and import_equal

if __name__=='__main__':main()
