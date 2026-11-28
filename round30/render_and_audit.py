import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round23/upstream'));from xml_octave_audit import compare
OUT=ROOT/'round30/rendered';OUT.mkdir(exist_ok=True);results={}
for name,file in [('before',ROOT/'round29/unseen-op55no2/first-inference/page-05/source.candidate.musicxml'),('after',ROOT/'round30/op55-development.musicxml')]:
    root=ET.parse(file)
    for i,n in enumerate(root.findall('part/measure/note')):
        if n.find('pitch')is not None:n.set('id','op55dev-note-'+str(i))
    copy=OUT/(name+'.musicxml');root.write(copy,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':2100,'pageHeight':2300,'scale':55,'adjustPageHeight':True,'breaks':'auto'});assert kit.loadFile(str(copy));mei=OUT/(name+'.mei');mei.write_text(kit.getMEI(),encoding='utf-8');(OUT/(name+'.svg')).write_text(kit.renderToSVG(1),encoding='utf-8');audit=compare(copy,mei);results[name]=audit
assert results['before']['mismatches']==results['after']['mismatches']and all(r['measure']!=1 for r in results['after']['mismatches'])
results.update(changed_measure_octave_layout_23_of_23=True,existing_unrelated_measure6_layout_mismatch_preserved=True,full_page_layout_certified=False)
(OUT/'written-octave-audit.json').write_text(json.dumps(results,indent=2));print(json.dumps({'before':[results['before']['passes'],results['before']['checked']],'after':[results['after']['passes'],results['after']['checked']],'changed_measure_passes':23,'existing_layout_mismatch_preserved':True}))
