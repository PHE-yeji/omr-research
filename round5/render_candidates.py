"""Render source-verified candidates; rendering is layout QA only."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from normalize_musicxml import normalize
out=ROOT/'round5/previews';out.mkdir(exist_ok=True)
rows=[]
for case,selected in [('p2',[11,12]),('p5',[4])]:
    filename='liebestraum3-p02'if case=='p2'else'liebestraum3-p05'
    path=ROOT/'round5'/('runner-'+case)/filename/'free-cadenza.candidate.musicxml'
    root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure');context={}
    for m in mm[:min(selected)-1]:
        for aa in m.findall('attributes'):
            for child in aa:
                if child.tag!='time':context[(child.tag,child.get('number',''))]=copy.deepcopy(child)
    for i,m in enumerate(mm,1):
        if i not in selected:part.remove(m)
    inherited=ET.Element('attributes')
    for child in context.values():inherited.append(child)
    part.find('measure').insert(0,inherited)
    raw=out/(case+'.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    xml=out/(case+'-verified-excerpt.musicxml');normalize(raw,xml);raw.unlink()
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':5000,'pageHeight':3100,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none','breaks':'encoded'})
    assert kit.loadData(xml.read_text(encoding='utf-8'))
    for i in range(1,kit.getPageCount()+1):(out/f'{case}-{i}.svg').write_text(kit.renderToSVG(i),encoding='utf-8')
    rows.append({'case':case,'source_candidate':str(path),'selected_local_measures':selected,'excerpt':str(xml),'render_pages':kit.getPageCount()})
(out/'manifest.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
