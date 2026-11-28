"""Independently check written/sounding octave layout after source scope export."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round23/upstream'))
from xml_octave_audit import compare
OUT=ROOT/'round29/written-octave-verification';OUT.mkdir(exist_ok=True);rows=[]
for name,file in [('op62',ROOT/'round29/op62-v1/candidate.musicxml'),('op53p14',ROOT/'round29/current-replay/op53-page-14/candidate.musicxml')]:
    root=ET.parse(file).getroot()
    for i,n in enumerate(root.findall('part/measure/note')):
        if n.find('pitch')is not None:n.set('id',name+'-note-'+str(i))
    xml=OUT/(name+'.musicxml');ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True);kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadFile(str(xml));mei=OUT/(name+'.mei');mei.write_text(kit.getMEI(),encoding='utf-8');audit=compare(xml,mei);rows.append({'case':name,**audit})
result={'rows':rows,'source_scope_written_and_sounding_octaves_agree':all(r['all_pass']for r in rows),'actual_candidate_unchanged':True,'scope':'layout semantics only, not whole recognition or full expression certification'};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps([{k:v for k,v in r.items()if k!='mismatches'}for r in rows],indent=2));assert result['source_scope_written_and_sounding_octaves_agree']
