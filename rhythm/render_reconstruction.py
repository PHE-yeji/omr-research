"""Render the reconstructed passage for layout review, not accuracy proof."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from normalize_musicxml import normalize
out=ROOT/'round4/previews';out.mkdir(exist_ok=True,parents=True)
root=ET.parse(ROOT/'round4/liebestraum3-p02.candidate.musicxml').getroot();part=root.find('part');measures=part.findall('measure')
context={}
for measure in measures[:10]:
    for aa in measure.findall('attributes'):
        for child in aa:
            if child.tag!='time':context[(child.tag,child.get('number',''))]=copy.deepcopy(child)
for m in measures:
    if m not in measures[10:12]:part.remove(m)
inherited=ET.Element('attributes')
for child in context.values():inherited.append(child)
part.findall('measure')[0].insert(0,inherited)
raw=out/'cadenza-excerpt.raw.musicxml';ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
normalized=out/'cadenza-excerpt.musicxml';normalize(raw,normalized);raw.unlink()
kit=verovio.toolkit()
kit.setOptions({'inputFrom':'musicxml','pageWidth':5300,'pageHeight':3100,'scale':40,
                'adjustPageHeight':True,'header':'none','footer':'none','breaks':'encoded'})
assert kit.loadData(normalized.read_text(encoding='utf-8'))
for i in range(1,kit.getPageCount()+1):(out/f'cadenza-{i}.svg').write_text(kit.renderToSVG(i),encoding='utf-8')
print(json.dumps({'pages':kit.getPageCount(),'excerpt':str(normalized)}))
