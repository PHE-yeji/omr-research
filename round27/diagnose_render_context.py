"""Separate invalid excerpt context from actual candidate import behavior."""
import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round27/render-context-controls';OUT.mkdir(exist_ok=True);candidate=ROOT/'round27/clock-v1/candidate.musicxml';rows=[]
for mode in ['full','first-no-empty','first-merged']:
    root=ET.parse(candidate).getroot();part=root.find('part');m=part.find('measure')
    if mode!='full':
        for other in part.findall('measure')[1:]:part.remove(other)
        for a in m.findall('attributes'):
            if not len(a):m.remove(a)
    if mode=='first-merged':
        attrs=ET.Element('attributes');seen={}
        for a in m.findall('attributes'):
            for c in a:seen[c.tag,c.get('number','')]=copy.deepcopy(c)
            m.remove(a)
        order=['footnote','level','divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style']
        for tag in order:
            for (key,number),c in seen.items():
                if key==tag:attrs.append(c)
        m.insert(0,attrs)
    xml=ET.tostring(root,encoding='unicode');(OUT/(mode+'.musicxml')).write_text(xml,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','breaks':'none'if mode!='full'else'auto','pageWidth':1800,'pageHeight':2200,'scale':60,'adjustPageHeight':True});assert kit.loadData(xml);(OUT/(mode+'.svg')).write_text(kit.renderToSVG(1),encoding='utf-8');mei=ET.fromstring(kit.getMEI());ns={'m':'http://www.music-encoding.org/ns/mei'};first=mei.find('.//m:measure',ns);staves=first.findall('m:staff',ns);rows.append({'mode':mode,'first_measure_mei_staff_numbers':[s.get('n')for s in staves],'staffdef_count':len(mei.findall('.//m:staffDef',ns))})
(OUT/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
