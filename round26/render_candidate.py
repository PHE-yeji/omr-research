"""Render actual candidate excerpt, retaining every recognition artifact."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import fitz,verovio
ROOT=Path(__file__).resolve().parents[1]
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns)
OUT=ROOT/'round26/rendered';OUT.mkdir(exist_ok=True);candidate=ROOT/'round26/clock-v1/candidate.musicxml';xml=ns['excerpt'](candidate,5,False);(OUT/'measure56.musicxml').write_text(xml,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','breaks':'none','pageWidth':1600,'pageHeight':1300,'scale':60,'adjustPageHeight':True});assert kit.loadData(xml);svg=kit.renderToSVG(1);(OUT/'measure56.svg').write_text(svg,encoding='utf-8');doc=fitz.open(stream=svg.encode(),filetype='svg');doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(OUT/'measure56.png');print(json.dumps({'actual_musicxml_rendered':True,'png':str(OUT/'measure56.png'),'warnings':kit.getLog()},indent=2))
