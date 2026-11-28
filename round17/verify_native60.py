"""Independent importer verification of both complete measured source voices."""
import argparse,collections,copy,hashlib,json,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True)
root=ET.parse(a.candidate).getroot();part=root.find('part');mm=part.findall('measure');context={}
for m in mm[:2]:
    for attrs in m.findall('attributes'):
        for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm):
    if i!=2:part.remove(m)
attrs=ET.Element('attributes')
for c in context.values():
    if c.tag=='time' and part.find('measure/attributes/time') is not None:continue
    attrs.append(c)
part.find('measure').insert(0,attrs);excerpt=a.out/'bar52.musicxml';ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
for c in part.findall('measure/attributes/clef'):c.attrib.pop('print-object',None)
ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':3100,'pageHeight':1500,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'});assert kit.loadData(excerpt.read_text())
starts={};ends={}
for r in kit.renderToTimemap():
    for i in r.get('on',[]):starts[i]=Fraction(r['qstamp']).limit_denominator(960)
    for i in r.get('off',[]):ends[i]=Fraction(r['qstamp']).limit_denominator(960)
actual=collections.Counter()
for i,t in starts.items():
    v=kit.getMIDIValuesForElement(i)
    if v and i in ends:actual[v['pitch'],t,ends[i]-t]+=1
ref=json.loads((ROOT/'reference/op27-bar52-60-source-checked.json').read_text());expected=collections.Counter()
def midi(p):return (int(p[-1])+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[p[1:-1]]
for e in ref['events']:expected[midi(e['pitch']),Fraction(e['onset']),Fraction(e['duration'])]+=1
dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':v}for(p,t,d),v in cc.items()]
result={'candidate':str(a.candidate),'candidate_sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'independent_importer':'Verovio actual timemap and MIDI pitches','source_notes':60,'imported_notes':sum(actual.values()),'exact_native_pitch_order_duration_matches':sum((actual&expected).values()),'complete_measure_pass':actual==expected,'native_end_quarters':str(max(ends.values())),'missing':dump(expected-actual),'extra':dump(actual-expected),'development_sample':True,'whole_page_certified':False,'general_goal_complete':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2));(a.out/'bar52.svg').write_text(kit.renderToSVG(1),encoding='utf-8');print(json.dumps(result,indent=2))
