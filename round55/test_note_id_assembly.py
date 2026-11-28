import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9')]
from run_checks import schema
from lxml import etree
OUT=ROOT/'round55/assembly-controls';OUT.mkdir(exist_ok=False);records=[]
for name,path,expected in [('old_page_local_id_collision',ROOT/'round55/export-controls-v2/positive.musicxml',False),('new_repeated_page_assembly',ROOT/'round55/export-controls-v3/positive.musicxml',True)]:
    root=ET.parse(path).getroot();part=root.find('part');measures=copy.deepcopy(part.findall('measure'))
    for i,m in enumerate(measures,len(measures)+1):m.set('number',str(i));part.append(m)
    target=OUT/(name+'.musicxml');ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);valid=schema().validate(etree.parse(str(target)));passed=valid==expected;records.append({'name':name,'passed':passed,'xsd_valid':valid,'expected':expected});assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
