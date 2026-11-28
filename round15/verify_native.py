"""Independent import of all3 systems of the frozen new-work cadenza."""
import argparse,collections,copy,json,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
path=args.candidate;root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure');context={}
for m in mm[:6]:
    for aa in m.findall('attributes'):
        for c in aa:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm,1):
    if i not in[7,8,9]:part.remove(m)
aa=ET.Element('attributes')
for c in context.values():
    # A free-cadenza excerpt must not reintroduce the preceding measured
    # section's time signature as a second attributes block.
    if c.tag=='time' and part.find('measure/attributes/time/senza-misura') is not None:continue
    aa.append(c)
part.find('measure').insert(0,aa);xml=out/'cadenza-excerpt.musicxml';ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml.read_text())
starts={};ends={}
for r in kit.renderToTimemap():
    for i in r.get('on',[]):starts[i]=Fraction(r['qstamp']).limit_denominator(960)
    for i in r.get('off',[]):ends[i]=Fraction(r['qstamp']).limit_denominator(960)
actual=collections.Counter()
for i,t in starts.items():
    m=kit.getMIDIValuesForElement(i)
    if m and i in ends:actual[m['pitch'],t,ends[i]-t]+=1
reference=json.loads((ROOT/'reference/op45-cadenza256-source-checked-v2.json').read_text());expected=collections.Counter()
for e in reference['events']:
    p=e['pitch'];midi=(int(p[-1])+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[p[1:-1]]
    expected[midi,Fraction(e['global_attack_index'],2),Fraction(1,2)]+=1
dump=lambda c:[{'midi_pitch':p,'written_onset_quarters':str(t),'written_duration_quarters':str(d),'multiplicity':n}for(p,t,d),n in c.items()]
result={'independent_importer':'Verovio actual timemap/MIDI pitch','expected_pitched_events':256,'imported_pitched_events':sum(actual.values()),
    'exact_native_pitch_written_order_duration_matches':sum((actual&expected).values()),'complete_cadenza_pass':actual==expected,
    'missing':dump(expected-actual),'extra':dump(actual-expected),'performance_seconds':None,'reference_used_by_inference':False,
    'general_goal_complete':False}
(out/'native-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in['missing','extra']},indent=2))
