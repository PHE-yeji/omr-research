"""Render a result through the previously verified MusicXML octave importer."""
import argparse,hashlib,json,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
import fitz,verovio
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
repo=Path('F:/workspace/omr-research/verovio-pr4542');binary=repo/'build/cli-zig/verovio.exe';assert hashlib.sha256(binary.read_bytes()).hexdigest()=='d46f4b465e0eaeb48ea304cc822a139194d484a9ed38a2bc8ce44f3446a87a70'
source=a.candidate.resolve();before=hashlib.sha256(source.read_bytes()).hexdigest();tree=ET.parse(source)
for i,n in enumerate(tree.findall('part/measure/note')):
    if n.find('pitch')is not None:n.set('id',f'round32-render-note-{i}')
xml=a.out/'display.musicxml';tree.write(xml,encoding='utf-8',xml_declaration=True);mei=a.out/'display.mei'
r=subprocess.run([str(binary),'-r',str(repo/'data'),'-f','musicxml','-t','mei','-o',str(mei),str(xml)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60);(a.out/'import.log').write_text(r.stdout+'\n'+r.stderr);assert r.returncode==0
kit=verovio.toolkit();kit.setOptions({'inputFrom':'mei','pageWidth':2100,'pageHeight':2800,'scale':55,'adjustPageHeight':True,'breaks':'auto'});assert kit.loadFile(str(mei));images=[]
for page in range(1,kit.getPageCount()+1):
    svg=kit.renderToSVG(page);path=a.out/f'page-{page:02}.svg';path.write_text(svg,encoding='utf-8')
    with fitz.open(stream=svg.encode(),filetype='svg') as doc:doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(a.out/f'page-{page:02}.png')
    images.append(str((a.out/f'page-{page:02}.png').resolve()))
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
record={'source_candidate':str(source),'source_candidate_sha256':before,'source_unchanged':True,'importer_binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'display_renderer':kit.getVersion(),'images':images,'rendering_does_not_increase_recognition_score':True}
(a.out/'provenance.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
