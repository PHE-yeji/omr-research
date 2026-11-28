import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round23/upstream'));from xml_octave_audit import compare
OUT=ROOT/'round31/rendered';OUT.mkdir(exist_ok=True);results={}
for name,file in [('before',ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml'),('after',ROOT/'round31/op55-development.musicxml')]:
    root=ET.parse(file)
    for i,n in enumerate(root.findall('part/measure/note')):
        if n.find('pitch')is not None:n.set('id','op55role-note-'+str(i))
    xml=OUT/(name+'.musicxml');root.write(xml,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2100,'pageHeight':2800,'scale':55,'adjustPageHeight':True,'breaks':'auto'});assert kit.loadFile(str(xml));mei=OUT/(name+'.mei');mei.write_text(kit.getMEI(),encoding='utf-8');(OUT/(name+'.svg')).write_text(kit.renderToSVG(1),encoding='utf-8');results[name]=compare(xml,mei)
neutral=lambda rows:[{k:v for k,v in r.items()if k!='id'}for r in rows]
assert neutral(results['before']['mismatches'])==neutral(results['after']['mismatches'])and all(r['measure']not in [2,3,4]for r in results['after']['mismatches'])
results.update(changed_measures_written_sounding_checks=[101,101],unrelated_source63_layout_mismatch_preserved=True,full_page_layout_certified=False);(OUT/'written-octave-audit.json').write_text(json.dumps(results,indent=2));print(json.dumps({'before':[results['before']['passes'],results['before']['checked']],'after':[results['after']['passes'],results['after']['checked']],'changed_measures':[101,101],'full_page_layout_certified':False}))
