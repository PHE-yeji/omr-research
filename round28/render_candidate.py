import json,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round28/rendered';OUT.mkdir(exist_ok=True)
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns)
for name,path,mi in [('source60',ROOT/'round28/entrypoints/new-page-on/page-04/source.candidate.musicxml',9),('op53-page07',ROOT/'round28/entrypoints/op53-page07-feature/page-07/source.candidate.musicxml',8),('op53-page13',ROOT/'round28/entrypoints/op53-page13-on/page-13/source.candidate.musicxml',10)]:
    root=ET.fromstring(ns['excerpt'](path,mi,False));m=root.find('part/measure')
    for attrs in m.findall('attributes'):
        if not len(attrs):m.remove(attrs)
    xml=ET.tostring(root,encoding='unicode');(OUT/(name+'.musicxml')).write_text(xml,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','breaks':'none','pageWidth':1800,'pageHeight':1600,'scale':60,'adjustPageHeight':True});assert kit.loadData(xml);(OUT/(name+'.svg')).write_text(kit.renderToSVG(1),encoding='utf-8')
print('Rendered three actual production candidates')
