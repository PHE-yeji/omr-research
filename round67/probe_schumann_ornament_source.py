import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2

R=Path(__file__).resolve().parents[1];O=R/'round67';sys.path[:0]=[str(R/'rhythm'),str(R/'scripts'),str(R/'experimental')]
from score_mapping import align

manifest=json.loads((O/'cached-complete-schumann/manifest.json').read_text());row=manifest['pages'][0];case=Path(row['case']);base,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject
inverse={v:int(k)for k,v in row['xml_boundary_measure_map'].items()};mi=inverse[9];notes=[n for n in base if n['measure']==mi and n['staff']=='1'];g=cv2.imread(str(case/'source.png'),0);points=[n['token'].get('image_coordinates')for n in notes if n['token'].get('image_coordinates')];left=max(0,round(min(p[0]for p in points)-120));right=min(g.shape[1],round(max(p[0]for p in points)+120));top=max(0,round(min(p[1]for p in points)-120));bottom=min(g.shape[0],round(max(p[1]for p in points)+120));target=O/'schumann-ornament-source.png';cv2.imwrite(str(target),g[top:bottom,left:right]);(O/'schumann-ornament-source-probe.json').write_text(json.dumps({'source_image':str(case/'source.png'),'canonical_measure':9,'raw_measure':mi,'crop_box':[left,top,right-left,bottom-top],'notes':[{k:n[k]for k in ['staff','voice','onset','duration','step','alter','octave','grace','token']}for n in notes],'source_candidate_reference_not_modified':True},indent=2));print(target)
