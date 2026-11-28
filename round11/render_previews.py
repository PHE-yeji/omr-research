"""Render corrected full page and source-mistimed polyphonic excerpt."""
import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import fitz,verovio
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round11/previews';out.mkdir(exist_ok=True)
for name,path,keep in [
 ('schubert220-corrected',ROOT/'round11/runner-schubert/page-01/source.candidate.musicxml',None),
 ('moonlight12-timing-failure',ROOT/'round11/moonlight-independent-test/page-01/source.candidate.musicxml',[12])]:
    root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure');context={}
    if keep:
        for m in mm[:min(keep)-1]:
            for aa in m.findall('attributes'):
                for c in aa:context[(c.tag,c.get('number',''))]=copy.deepcopy(c)
        for i,m in enumerate(mm,1):
            if i not in keep:part.remove(m)
        inherited=ET.Element('attributes')
        for c in context.values():inherited.append(c)
        part.find('measure').insert(0,inherited)
    xml=out/(name+'.musicxml');ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2800,'pageHeight':3700,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'})
    assert kit.loadData(xml.read_text(encoding='utf-8'))
    for page in range(1,kit.getPageCount()+1):(out/f'{name}-{page}.svg').write_text(kit.renderToSVG(page),encoding='utf-8')
    print(json.dumps({'name':name,'pages':kit.getPageCount()}))
doc=fitz.open(ROOT/'round11/new-work/beethoven-moonlight.pdf')
doc[0].get_pixmap(dpi=150,clip=fitz.Rect(445,625,575,755)).save(str(out/'moonlight12-source.png'))
