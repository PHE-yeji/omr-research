"""Compare an independent importer's symbolic playback to source answers."""
import argparse,collections,hashlib,json
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--measure-quarters',type=int,required=True);ap.add_argument('--pickup-quarters',type=Fraction);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--require-all',action='store_true');args=ap.parse_args()
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(args.candidate.read_text())
tm=kit.renderToTimemap();starts={};ends={}
for row in tm:
    for i in row.get('on',[]):starts[i]=Fraction(row['qstamp']).limit_denominator(960)
    for i in row.get('off',[]):ends[i]=Fraction(row['qstamp']).limit_denominator(960)
actual=collections.Counter()
for i,onset in starts.items():
    midi=kit.getMIDIValuesForElement(i)
    if midi and i in ends:actual[(midi['pitch'],onset,ends[i]-onset)]+=1
reference=json.loads(args.reference.read_text());expected=collections.Counter()
for e in reference['events']:
    if e['rest']:continue
    p=e['pitch'];step=p[0];accidental=p[1:-1];octave=int(p[-1]);midi=(octave+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[step]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[accidental]
    start=Fraction((e['measure_index']-1)*args.measure_quarters)
    if args.pickup_quarters is not None and e['measure_index']>1:start+=args.pickup_quarters-args.measure_quarters
    expected[(midi,start+Fraction(e['onset']),Fraction(e['duration']))]+=1
def rows(counter):return [{'midi_pitch':p,'onset_quarters':str(t),'duration_quarters':str(d),'multiplicity':n}for(p,t,d),n in counter.items()]
missing=expected-actual;extra=actual-expected
result={'candidate':str(args.candidate),'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
 'independent_importer':'Verovio actual timemap and MIDI pitch values','expected_pitched_events':sum(expected.values()),'imported_pitched_events':sum(actual.values()),
 'exact_native_pitch_onset_duration_matches':sum((expected&actual).values()),'last_imported_quarter_timestamp':str(max(ends.values())),
 'expected_endpoint_quarters':str(max(e['measure_index']for e in reference['events'])*args.measure_quarters+(args.pickup_quarters-args.measure_quarters if args.pickup_quarters is not None else 0)),
 'source_pickup_quarters':str(args.pickup_quarters)if args.pickup_quarters is not None else None,
 'all_source_notes_pass_after_independent_import':not missing and not extra,'missing':rows(missing),'extra':rows(extra),
 'expression_slurs_ties_certified':False,'symbolic_quarter_units_not_performance_seconds':True,'reference_used_by_inference':False}
args.out.write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in['missing','extra']},indent=2))
if args.require_all:assert not missing and not extra
