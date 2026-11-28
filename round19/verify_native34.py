"""Actual independent import certifies pitch inventory, not ornament playback."""
import argparse,collections,copy,hashlib,json,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True)
root=ET.parse(a.candidate).getroot();part=root.find('part');mm=part.findall('measure');context={}
for m in mm[:10]:
    for attrs in m.findall('attributes'):
        for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm):
    if i!=10:part.remove(m)
attrs=ET.Element('attributes')
for c in context.values():
    if c.tag=='time'and part.find('measure/attributes/time')is not None:continue
    attrs.append(c)
part.find('measure').insert(0,attrs)
for c in part.findall('measure/attributes/clef'):c.attrib.pop('print-object',None)
file=a.out/'excerpt.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':3100,'pageHeight':1800,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'});assert kit.loadData(file.read_text());timemap=kit.renderToTimemap();mei=ET.fromstring(kit.getMEI());ns={'m':'http://www.music-encoding.org/ns/mei'}
ref=json.loads((ROOT/'reference/op27-bar60-34-source-inventory.json').read_text());midi=lambda p:(int(p[-1])+1)*12+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]+{'':0,'b':-1,'#':1,'bb':-2,'##':2}[p[1:-1]]
actual=[];ornaments=[]
for n in mei.findall('.//m:note',ns):
    identifier=n.get('{http://www.w3.org/XML/1998/namespace}id');v=kit.getMIDIValuesForElement(identifier)
    if v:actual.append(v['pitch'])
    if v and n.get('grace'):ornaments.append(v['pitch'])
expected=list(map(midi,ref['small_pitches']+ref['ordinary_pitches']+ref['opening_chord']+ref['held_principals']))
count=collections.Counter;result={'candidate':str(a.candidate),'candidate_sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'source_pitches':34,'actual_imported_pitches':len(actual),'exact_native_pitch_inventory_matches':sum((count(actual)&count(expected)).values()),
 'native_pitch_inventory_pass':count(actual)==count(expected),'native_small_group_order_pitch_pass':ornaments==list(map(midi,ref['small_pitches'])),'native_small_group_count':len(ornaments),
 'ornament_exact_playback_timing_certified':False,'editorial_grace_semantics_not_literal_source_grace':True,'global_alignment_with_accompaniment_certified':False,'ties_and_expression_certified':False,'general_goal_complete':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2));(a.out/'excerpt.svg').write_text(kit.renderToSVG(1),encoding='utf-8');(a.out/'imported.mei').write_text(kit.getMEI(),encoding='utf-8');print(json.dumps(result,indent=2))
