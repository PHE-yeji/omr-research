"""Render editable source-checked excerpts; retain global divisions."""
import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import fitz,verovio
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round10/previews';out.mkdir(exist_ok=True)
for name,path,measures in [
 ('arabesque12',ROOT/'round10/checks-final/arabesque/candidate.musicxml',[1]),
 ('schubert-frozen-firstpage',ROOT/'round10/schubert-independent-test/page-01/source.candidate.musicxml',list(range(1,21)))]:
    root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure')
    for i,m in enumerate(mm,1):
        if i not in measures:part.remove(m)
    xml=out/(name+'.musicxml');ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2600,'pageHeight':3600,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'})
    assert kit.loadData(xml.read_text(encoding='utf-8'))
    for page in range(1,kit.getPageCount()+1):(out/f'{name}-{page}.svg').write_text(kit.renderToSVG(page),encoding='utf-8')
    print(json.dumps({'name':name,'pages':kit.getPageCount()}))
doc=fitz.open(ROOT/'round10/new-work/schubert-op90-no2.pdf')
# Enlarged source second system begins with the explicit E-sharp.
doc[0].get_pixmap(dpi=180,clip=fitz.Rect(65,305,220,425)).save(str(out/'schubert-source-Esharp-bar4.png'))
