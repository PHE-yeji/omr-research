"""Render actual repaired source52, retaining inferred ratio as hidden number."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round27/rendered';OUT.mkdir(exist_ok=True)
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns)
xml=ns['excerpt'](ROOT/'round27/clock-v1/candidate.musicxml',1,False);(OUT/'measure52-initial-excerpt.musicxml').write_text(xml,encoding='utf-8')
root=ET.fromstring(xml);m=root.find('part/measure')
for attrs in m.findall('attributes'):
    if not len(attrs):m.remove(attrs)
xml=ET.tostring(root,encoding='unicode');(OUT/'measure52.musicxml').write_text(xml,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','breaks':'none','pageWidth':1600,'pageHeight':1300,'scale':60,'adjustPageHeight':True});assert kit.loadData(xml);(OUT/'measure52.svg').write_text(kit.renderToSVG(1),encoding='utf-8');(OUT/'measure52.mei').write_text(kit.getMEI(),encoding='utf-8');print(json.dumps({'actual_candidate_rendered':True,'svg':str(OUT/'measure52.svg'),'not_a_reference_render':True,'synthetic_empty_excerpt_attributes_removed':True,'candidate_unchanged':True}))
