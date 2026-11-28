"""Read-only diagnosis of XML-to-MEI timing; no recognition changes."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
R=Path(__file__).resolve().parents[1];O=R/'round61';ns={'m':'http://www.music-encoding.org/ns/mei'}
rows=[]
for label,path in [('reference',R/'round47/evaluation-only-publisher.musicxml'),('old',R/'round60/actual-complete-schumann/candidate.musicxml'),('new',O/'assembled-development-v1.musicxml')]:
 root=ET.parse(path).getroot()
 for i,m in enumerate(root.findall('part/measure'),1):
  for j,n in enumerate(m.findall('note')):n.set('id',f'n-{i}-{j}')
 kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(ET.tostring(root,encoding='unicode'));mei=ET.fromstring(kit.getMEI());ms=mei.findall('.//m:measure',ns);m=ms[8]
 (O/f'importer-{label}-measure9.xml').write_text(ET.tostring(m,encoding='unicode'))
 t=[q for q in kit.renderToTimemap()if any(x.startswith(('n-9-','n-10-'))for x in q.get('on',[]))]
 rows.append({'label':label,'version':kit.getVersion(),'measure9':ET.tostring(m,encoding='unicode'),'timemap9and10':t})
(O/'importer-diagnosis-v1.json').write_text(json.dumps(rows,indent=2))
for r in rows:
 print(r['label'],r['version']);print(r['measure9']);print(r['timemap9and10'])
