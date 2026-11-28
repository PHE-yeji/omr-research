"""Actual import of source-read28 septuplet notes after meter-context repair."""
import argparse,collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=True)
root=ET.parse(a.candidate).getroot();part=root.find('part');mm=part.findall('measure');context={}
for m in mm[:14]:
    for attrs in m.findall('attributes'):
        for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm):
    if i!=14:part.remove(m)
m=part.find('measure');attrs=ET.Element('attributes')
for c in context.values():attrs.append(c)
m.insert(0,attrs)
for c in list(m):
    if c.tag in ['backup','forward'] or c.tag=='note'and c.findtext('staff')!='1' or c.tag=='direction'and c.findtext('staff','1')!='1':m.remove(c)
excerpt=a.out/'septuplets.musicxml';ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
reference=json.loads((ROOT/'reference/op27-no2-last-two-septuplets-manual-author-source.json').read_text())
expected=collections.Counter()
def midi(p):return (int(p[-1])+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[p[1:-1]]
for i,chord in enumerate(reference['expected_chords']):
    for p in chord:expected[midi(p),Fraction(i*3,14),Fraction(3,14)]+=1
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2200,'pageHeight':1800,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'});assert kit.loadData(excerpt.read_text())
starts={};ends={}
for r in kit.renderToTimemap():
    for i in r.get('on',[]):starts[i]=Fraction(r['qstamp']).limit_denominator(960)
    for i in r.get('off',[]):ends[i]=Fraction(r['qstamp']).limit_denominator(960)
actual=collections.Counter()
for i,t in starts.items():
    v=kit.getMIDIValuesForElement(i)
    if v and i in ends:actual[v['pitch'],t,ends[i]-t]+=1
_,events=analyze(a.candidate);selected=[e for e in events if e['measure_index']==15 and e['staff']=='1'and not e['rest']]
meter=[(t.findtext('beats'),t.findtext('beat-type'))for t in ET.parse(a.candidate).getroot().findall('part/measure/attributes/time')if t.find('senza-misura')is None]
ratio=len(selected)==28 and all(e['actual_notes']=='7'and e['normal_notes']=='6'and Fraction(e['duration'])==Fraction(3,14)for e in selected)
schema().assertValid(__import__('lxml').etree.parse(str(a.candidate)))
result={'candidate':str(a.candidate),'candidate_sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'source_checked_native_matches':sum((expected&actual).values()),'expected_source_notes':28,'native_exact_pitch_order_duration':actual==expected,'actual_ratio_7_to_6_retained':ratio,'all_printed_or_restored_meters_6_8':all(x==('6','8')for x in meter),'meters':meter,'xsd_valid':True,'whole_page_certified':False,'general_goal_complete':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2));(a.out/'septuplets.svg').write_text(kit.renderToSVG(1),encoding='utf-8');print(json.dumps(result,indent=2))
