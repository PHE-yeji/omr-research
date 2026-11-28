"""Independent Verovio imported playback clock, in symbolic quarter units."""
import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from voice_serialization import canonicalize
out=ROOT/'round12/native-import';out.mkdir(exist_ok=True)
source=ROOT/'round12/runner-moonlight/page-01/source.candidate.musicxml';candidate=out/'moonlight.musicxml';canonicalize(source,candidate)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(candidate.read_text())
tm=kit.renderToTimemap();starts={};ends={}
for row in tm:
    for i in row.get('on',[]):starts[i]=Fraction(row['qstamp']).limit_denominator(960)
    for i in row.get('off',[]):ends[i]=Fraction(row['qstamp']).limit_denominator(960)
actual=collections.Counter()
for i,onset in starts.items():
    midi=kit.getMIDIValuesForElement(i)
    if midi and i in ends:actual[(midi['pitch'],onset,ends[i]-onset)]+=1
ref=json.loads((ROOT/'reference/moonlight-page01-manual-author-source.json').read_text());expected=collections.Counter()
for e in ref['events']:
    if e['rest']:continue
    p=e['pitch'];name=p[0];accidental=p[1:-1];octave=int(p[-1]);midi=(octave+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[name]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[accidental]
    expected[(midi,Fraction((e['measure_index']-1)*4)+Fraction(e['onset']),Fraction(e['duration']))]+=1
missing=expected-actual;extra=actual-expected;result={'expected_pitched_events':sum(expected.values()),'imported_pitched_events':sum(actual.values()),
 'exact_native_import_pitch_onset_duration_matches':sum((expected&actual).values()),'last_imported_quarter_timestamp':str(max(ends.values())),
 'expected_endpoint_quarters':'48','missing':str(missing),'extra':str(extra),'all_source_notes_pass_after_independent_import':not missing and not extra,
 'symbolic_quarter_units_not_performance_seconds':True}
(out/'moonlight-timing.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
