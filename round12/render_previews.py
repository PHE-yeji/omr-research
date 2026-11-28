import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import fitz,verovio
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round12/previews';out.mkdir(exist_ok=True)
for name,path,which in [
 ('moonlight12-clock-corrected',ROOT/'round12/runner-moonlight-final/page-01/source.candidate.musicxml',12),
 ('op53-short8va-corrected',ROOT/'round12/runner-op53-p05-final/page-05/source.candidate.musicxml',1),
 ('pathetique08-tuplets-failure',ROOT/'round12/runner-pathetique-final/page-01/source.candidate.musicxml',8)]:
    root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure');context={}
    for m in mm[:which-1]:
        for aa in m.findall('attributes'):
            for c in aa:context[(c.tag,c.get('number',''))]=copy.deepcopy(c)
    for i,m in enumerate(mm,1):
        if i!=which:part.remove(m)
    if context:
        aa=ET.Element('attributes')
        for c in context.values():aa.append(c)
        part.find('measure').insert(0,aa)
    xml=out/(name+'.musicxml');ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':3100,'pageHeight':2600,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'})
    assert kit.loadData(xml.read_text(encoding='utf-8'))
    for page in range(1,kit.getPageCount()+1):(out/f'{name}-{page}.svg').write_text(kit.renderToSVG(page),encoding='utf-8')
    print(json.dumps({'name':name,'pages':kit.getPageCount()}))
d=fitz.open(ROOT/'round12/new-work/beethoven-pathetique-adagio.pdf')
d[0].get_pixmap(dpi=180,clip=fitz.Rect(465,290,572,405)).save(str(out/'pathetique08-source.png'))
doc=fitz.open(ROOT.parent/'chopin-op53-comparison/input/chopin-op53.pdf')
doc[4].get_pixmap(dpi=180,clip=fitz.Rect(68,17,112,72)).save(str(out/'op53-short8va-source.png'))
