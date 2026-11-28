import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round19/editorial-v1/native';out.mkdir(exist_ok=True)
root=ET.parse(ROOT/'round19/editorial-v1/candidate.musicxml').getroot();part=root.find('part');mm=part.findall('measure');context={}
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
file=out/'excerpt.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':3100,'pageHeight':1600,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'});assert kit.loadData(file.read_text());(out/'excerpt.svg').write_text(kit.renderToSVG(1),encoding='utf-8');(out/'imported.mei').write_text(kit.getMEI(),encoding='utf-8');print('rendered')
