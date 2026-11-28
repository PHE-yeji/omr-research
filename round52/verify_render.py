import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round52';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
directory=OUT/'rendered-lane-page1';xml=ET.parse(directory/'display.musicxml');mei=ET.parse(directory/'display.mei');ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';measure=mei.findall('.//m:measure',ns)[1];divisions=int(xml.findtext('part/measure/attributes/divisions'));notes=[n for n in read(xml.getroot())if n['measure']==2 and n['voice']=='1'];fields=['staff','voice','onset','duration','step','alter','octave'];expected={n['node'].get('id'):{k:n[k]for k in fields}for n in notes};actual={}
for staff in measure.findall('m:staff',ns):
    for layer in staff.findall('m:layer',ns):
        if layer.get('n')!='1':continue
        cursor=F(0)
        for node in layer.iter():
            kind=node.tag.split('}')[-1]
            if kind not in['note','rest','space','mRest']or node.get('dur.ppq')is None:continue
            duration=F(int(node.get('dur.ppq')),divisions)
            if kind=='note':
                accidental=node.get('accid.ges',node.get('accid'));child=node.find('m:accid',ns)
                if accidental is None and child is not None:accidental=child.get('accid.ges',child.get('accid'))
                actual[node.get(xmlid)]={'staff':node.get('staff',staff.get('n')),'voice':layer.get('n'),'onset':str(cursor),'duration':str(duration),'step':node.get('pname').upper(),'alter':{None:0,'n':0,'s':1,'f':-1,'ss':2,'ff':-2}[accidental],'octave':int(node.get('oct'))}
            cursor+=duration
assert expected==actual and len(actual)==5,(expected,actual);assert not any(n.find('time-modification')is not None for n in xml.findall('part/measure')[1].findall('note')if n.findtext('voice')=='1');result={'all_passed':True,'rendered_complete_lane_notes':5,'all_rendered_pitch_staff_voice_onset_duration_equal':True,'other_lanes_not_certified':True,'rendered_first_lane_has_no_tuplet_scaling':True};(OUT/'render-verification.json').write_text(json.dumps(result,indent=2));(OUT/'render-capture.json').write_text(json.dumps({'directory':str(directory),'measure_id':measure.get(xmlid)},indent=2));print(json.dumps(result))
