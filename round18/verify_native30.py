"""Independent written-time import for29 timed roles plus grace identity."""
import argparse,collections,copy,hashlib,json,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True)
root=ET.parse(a.candidate).getroot();part=root.find('part');mm=part.findall('measure');context={}
for m in mm[:7]:
    for attrs in m.findall('attributes'):
        for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm):
    if i!=7:part.remove(m)
attrs=ET.Element('attributes')
for c in context.values():
    if c.tag=='time'and part.find('measure/attributes/time') is not None:continue
    attrs.append(c)
part.find('measure').insert(0,attrs)
for c in part.findall('measure/attributes/clef'):c.attrib.pop('print-object',None)
excerpt=a.out/'bar45.musicxml';ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2400,'pageHeight':1600,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'});assert kit.loadData(excerpt.read_text())
mei=ET.fromstring(kit.getMEI());ns={'m':'http://www.music-encoding.org/ns/mei'};graces=mei.findall('.//m:note[@grace]',ns);grace_ids={n.get('{http://www.w3.org/XML/1998/namespace}id')for n in graces}
starts={};ends={}
for r in kit.renderToTimemap():
    for i in r.get('on',[]):starts[i]=Fraction(r['qstamp']).limit_denominator(960)
    for i in r.get('off',[]):ends[i]=Fraction(r['qstamp']).limit_denominator(960)
actual=collections.Counter()
for i,t in starts.items():
    v=kit.getMIDIValuesForElement(i)
    if v and i in ends and i not in grace_ids:actual[v['pitch'],t,ends[i]-t]+=1
reference=json.loads((ROOT/'reference/op27-bar45-30-source-checked.json').read_text());expected=collections.Counter()
def midi(p):return (int(p[-1])+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[p[1:-1]]
for e in reference['events']:
    if not e['grace']:expected[midi(e['pitch']),Fraction(e['onset']),Fraction(e['duration'])]+=1
def gp(n):
    acc=n.find('m:accid',ns);return {'pname':n.get('pname'),'oct':n.get('oct'),'accid':None if acc is None else acc.get('accid.ges',acc.get('accid')),'grace':n.get('grace')}
grace_details=[gp(n)for n in graces];grace_pass=len(graces)==1 and grace_details[0]['pname']=='f'and grace_details[0]['oct']=='5'and grace_details[0]['accid']=='s'
dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':v}for(p,t,d),v in cc.items()]
# Preserve actual unmodified playback evidence. Separately import a copy
# with grace removed solely to test written metrical time; never modify the
# deliverable or claim that the player's grace realization matched it.
raw={'exact_matches':sum((actual&expected).values()),'missing':dump(expected-actual),'extra':dump(actual-expected)}
clean=copy.deepcopy(root)
for measure in clean.findall('part/measure'):
    for note in list(measure.findall('note')):
        if note.find('grace') is not None:measure.remove(note)
clean_path=a.out/'written-time-no-grace-control.musicxml';ET.ElementTree(clean).write(clean_path,encoding='utf-8',xml_declaration=True)
clock=verovio.toolkit();assert clock.loadData(clean_path.read_text());ss={};ee={}
for row in clock.renderToTimemap():
    for i in row.get('on',[]):ss[i]=Fraction(row['qstamp']).limit_denominator(960)
    for i in row.get('off',[]):ee[i]=Fraction(row['qstamp']).limit_denominator(960)
written=collections.Counter()
for i,t in ss.items():
    v=clock.getMIDIValuesForElement(i)
    if v and i in ee:written[v['pitch'],t,ee[i]-t]+=1
result={'candidate':str(a.candidate),'candidate_sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'independent_importer':'Verovio actual timemap/MIDI; grace identity retained in original MEI; written-time control removes grace only in separate evaluation copy','expected_timed_roles':29,'imported_timed_roles':sum(written.values()),'exact_native_written_time_matches':sum((written&expected).values()),'all_written_timed_roles_pass':written==expected,'unmodified_playback':raw,'unmodified_playback_exact_timing_pass':actual==expected,'grace_details':grace_details,'actual_grace_identity_preserved':grace_pass,'grace_performance_seconds':None,'complete_measure_pitch_written_rhythm_pass':written==expected and grace_pass,'missing':dump(expected-written),'extra':dump(written-expected),'general_goal_complete':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2));(a.out/'bar45.svg').write_text(kit.renderToSVG(1),encoding='utf-8');(a.out/'imported.mei').write_text(kit.getMEI(),encoding='utf-8');print(json.dumps(result,indent=2))
