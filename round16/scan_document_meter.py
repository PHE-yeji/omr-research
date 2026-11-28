"""Scan all actual pages of one document; preserve uncertain context."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round16'))
from meter_reader import detect
paths=[ROOT/'round16/op27-context-page1/page-01']+[ROOT/'round16/op27-context-middle'/f'page-{i:02}'for i in range(2,6)]+[ROOT/'round8/op27-independent-test/baseline/page-06']
out=ROOT/'round16/document-meter';out.mkdir(exist_ok=True);rows=[]
for page,c in enumerate(paths,1):
    gray=cv2.imread(str(c/'source.png'),0);seg=json.loads((c/'segmentation.json').read_text());r=detect(gray,seg)
    tokens=json.loads((c/'tokens.json').read_text());tt=[t for v in tokens for t in v if t['rhythm'].startswith('timeSignature')]
    root=ET.parse(c/'source.musicxml').getroot();times=[{'beats':t.findtext('beats'),'beat_type':t.findtext('beat-type')}for t in root.findall('part/measure/attributes/time')]
    result={'page':page,'case':str(c),'source_sha256':hashlib.sha256((c/'source.png').read_bytes()).hexdigest(),'source_meter_read':r,'model_meter_tokens':tt,'baseline_xml_meters':times}
    (out/f'page-{page:02}.json').write_text(json.dumps(result,indent=2));rows.append(result)
    print(json.dumps({'page':page,'actual_meters':[(v['staff_index'],v['numerator'],v['denominator'])for v in r['accepted']],'review':len(r['review']),'model_meter_count':len(tt),'baseline_xml_meters':times}),flush=True)
(out/'results.json').write_text(json.dumps({'pages':rows,'automatic_cross_page_application':False,'absence_of_detected_meter_change_is_not_proof':True,'general_goal_complete':False},indent=2))
