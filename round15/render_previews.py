import json
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round15/previews';out.mkdir(exist_ok=True)
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':3100,'pageHeight':2600,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'})
assert kit.loadData((ROOT/'round15/runner-op45-final/native/cadenza-excerpt.musicxml').read_text())
for page in range(1,kit.getPageCount()+1):(out/f'op45-cadenza-{page}.svg').write_text(kit.renderToSVG(page),encoding='utf-8')
print(json.dumps({'pages':kit.getPageCount()}))
