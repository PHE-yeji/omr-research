import json
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round29/rendered';OUT.mkdir(exist_ok=True);file=ROOT/'round29/op62-v1/candidate.musicxml';kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2100,'pageHeight':2300,'scale':55,'adjustPageHeight':True,'breaks':'auto'});assert kit.loadFile(str(file));(OUT/'op62.svg').write_text(kit.renderToSVG(1),encoding='utf-8');(OUT/'op62.mei').write_text(kit.getMEI(),encoding='utf-8');print(json.dumps({'pages':kit.getPageCount(),'actual_candidate':str(file),'svg':str(OUT/'op62.svg')}))
