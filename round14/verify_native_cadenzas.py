"""Evaluate four full source-read cadenzas through actual Verovio import.

Quarter units represent written free-cadenza ordering placeholders only.
No elapsed seconds or fixed tuplet ratio is asserted.
"""
import argparse,collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--pages',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
paths={r['page']:Path(r['candidate'])for r in json.loads(args.pages.read_text())}
old=json.loads((ROOT/'regression-op53-round3/verification.json').read_text());refs=next(v for v in old.values()if isinstance(v,list)and len(v)==4 and all(isinstance(x,dict)and'reference_right'in x for x in v))
def midi(p):return (int(p[-1])+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[p[1:-1]]
results=[]
for ref in refs:
    page,mi=ref['page'],ref['measure_index'];path=paths[page];root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure');context={}
    for m in mm[:mi-1]:
        for aa in m.findall('attributes'):
            for c in aa:context[c.tag,c.get('number','')]=copy.deepcopy(c)
    for i,m in enumerate(mm,1):
        if i!=mi:part.remove(m)
    if context:
        aa=ET.Element('attributes')
        for c in context.values():aa.append(c)
        part.find('measure').insert(0,aa)
    xml=args.out/f'page-{page:02}-cadenza.musicxml';ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml.read_text())
    starts={};ends={}
    for r in kit.renderToTimemap():
        for i in r.get('on',[]):starts[i]=Fraction(r['qstamp']).limit_denominator(960)
        for i in r.get('off',[]):ends[i]=Fraction(r['qstamp']).limit_denominator(960)
    actual=collections.Counter()
    for i,t in starts.items():
        m=kit.getMIDIValuesForElement(i)
        if m and i in ends:actual[m['pitch'],t,ends[i]-t]+=1
    expected=collections.Counter();prefix=['F3','Db4','F4','Bb1','F2','Db3']if page==2 else['F4','Db5','F5','Bb2','F3','Db4']
    for p in prefix:expected[midi(p),Fraction(0),Fraction(1,2)]+=1
    for hand in ['right','left']:
        for i,p in enumerate(ref['reference_'+hand]):expected[midi(p),Fraction(i+1,2),Fraction(1,2)]+=1
    dump=lambda c:[{'midi_pitch':p,'written_order_quarters':str(t),'written_duration_quarters':str(d),'multiplicity':n}for(p,t,d),n in c.items()]
    result={'page':page,'measure':mi,'candidate':str(path),'candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'expected_pitched_events':sum(expected.values()),'imported_pitched_events':sum(actual.values()),
        'exact_native_pitch_written_order_duration_matches':sum((expected&actual).values()),
        'native_complete_cadenza_pass':actual==expected,'missing':dump(expected-actual),'extra':dump(actual-expected),
        'performance_seconds':None,'fixed_tuplet_ratio_claimed':False,'free_cadenza_written_placeholders_only':True,
        'expression_and_original_engraving_certified':False,'reference_used_by_inference':False}
    (args.out/f'page-{page:02}-verification.json').write_text(json.dumps(result,indent=2));results.append(result)
    print(json.dumps({k:v for k,v in result.items()if k not in['missing','extra']},indent=2),flush=True)
summary={'results':results,'source_pitched_events':sum(r['expected_pitched_events']for r in results),
    'exact_native_matches':sum(r['exact_native_pitch_written_order_duration_matches']for r in results),
    'all_four_native_pass':all(r['native_complete_cadenza_pass']for r in results),'performance_seconds':None,'general_goal_complete':False}
(args.out/'results.json').write_text(json.dumps(summary,indent=2));assert summary['all_four_native_pass']
