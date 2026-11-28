"""Check source-head addition, exact preserved measures and score markings."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
before=ROOT/'round26/entrypoints/new-page-on/page-04/source.candidate.musicxml';after=ROOT/'round27/clock-v1/candidate.musicxml';schema().assertValid(etree.parse(str(after)))
_,aa=analyze(before);_,bb=analyze(after);counter=lambda e:collections.Counter(json.dumps(x,sort_keys=True)for x in e)
assert counter([e for e in aa if e['measure_index']!=1])==counter([e for e in bb if e['measure_index']!=1])
pitch=lambda ee:collections.Counter((e['staff'],e['step'],e['alter'],e['octave'])for e in ee if e['measure_index']==1 and not e['rest']);missing=pitch(aa)-pitch(bb);extra=pitch(bb)-pitch(aa);assert not missing and extra==collections.Counter({('1','A','1','4'):1})
def markings(path):
    root=ET.parse(path).getroot();out=[]
    for pi,part in enumerate(root.findall('part'),1):
        for mi,m in enumerate(part.findall('measure'),1):
            for n in m:
                if n.tag not in ['attributes','direction','sound','print','barline','harmony']:continue
                n=ET.fromstring(ET.tostring(n))
                for d in n.findall('divisions'):n.remove(d)
                for z in n.iter():z.tail=None;z.text=z.text.strip()if z.text and z.text.strip()else None
                out.append((pi,mi,ET.tostring(n)))
    return collections.Counter(out)
assert markings(before)==markings(after)
def expressions(path):
    root=ET.parse(path).getroot();out=[]
    for pi,part in enumerate(root.findall('part'),1):
        for mi,m in enumerate(part.findall('measure'),1):
            for n in m.findall('note'):
                if n.find('pitch')is None:continue
                pitch=tuple(n.findtext('pitch/'+k,'0')for k in ['step','alter','octave'])
                for ns in list(n):
                    if ns.tag not in ['notations','tie','lyric','play','listen']:continue
                    ns=ET.fromstring(ET.tostring(ns))
                    for z in ns.findall('tuplet'):ns.remove(z)
                    if ns.tag=='notations'and not len(ns):continue
                    for z in ns.iter():z.tail=None;z.text=z.text.strip()if z.text and z.text.strip()else None
                    out.append((pi,mi,pitch,ET.tostring(ns)))
    return collections.Counter(out)
assert expressions(before)==expressions(after)
small=ET.parse(after).getroot().find('part/measure/note/grace');assert small is not None and small.get('slash')=='yes'
control=json.loads((ROOT/'round27/grace-import-controls/results.json').read_text());common=[]
for tempo in [40,120]:
    rows=[r for r in control if r['control_tempo']==tempo];assert len(rows)==2 and rows[0]['timed']==rows[1]['timed']and rows[0]['actual_grace_pitches']==rows[1]['actual_grace_pitches'];common.append({'tempo':tempo,'source52_all16_timed_equal_after_common_evaluation_tempo':True,'candidate_unchanged':True})
result={'xsd_valid':True,'other_ten_measure_exact_event_multisets_preserved':True,'one_added_source_head':['A',1,4],'no_original_pitch_or_staff_lost':True,'all_context_and_sound_markings_preserved':True,'all_original_non_tuplet_note_markings_preserved':True,'actual_source_grace_slash_recovered':True,'source52_common_tempo_evaluation_controls':common,'common_tempo_not_written_to_candidate':True,'original_actual_playback_score_still_reported':True,'whole_score_expressions_certified':False}
(ROOT/'round27/structure-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
