import json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round20/new-work'
with zipfile.ZipFile(out/'evaluation-only-publisher.mxl')as z:
    container=ET.fromstring(z.read('META-INF/container.xml'));file=next(e.get('full-path')for e in container.iter()if e.tag.endswith('rootfile'))
    (out/'evaluation-only-publisher.musicxml').write_bytes(z.read(file))
root=ET.parse(out/'evaluation-only-publisher.musicxml').getroot()
print(json.dumps({'rootfile':file,'parts':[(p.get('id'),len(p.findall('measure')))for p in root.findall('part')],
 'last_measures':[(m.get('number'),[p.attrib for p in m.findall('print')])for m in root.findall('part/measure')[-15:]]},indent=2))
