import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round55';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
from source_actual_rests import events
directory=OUT/'rendered-missing-body-v2';xml=ET.parse(directory/'display.musicxml');mei=ET.parse(directory/'display.mei');ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';m=mei.findall('.//m:measure',ns)[1];division=int(xml.findtext('part/measure/attributes/divisions'));fields=['staff','voice','onset','duration','step','alter','octave'];expected={n['node'].get('id'):{k:n[k]for k in fields}for n in read(xml.getroot())if n['measure']==2};actual={};actual_rests=[];lane_lengths=[]
def note(n,staff,voice,onset,duration):
    accidental=n.get('accid.ges',n.get('accid'));child=n.find('m:accid',ns)
    if accidental is None and child is not None:accidental=child.get('accid.ges',child.get('accid'))
    actual[n.get(xmlid)]={'staff':n.get('staff',staff),'voice':voice,'onset':str(onset),'duration':str(duration),'step':n.get('pname').upper(),'alter':{None:0,'n':0,'s':1,'f':-1,'ss':2,'ff':-2}[accidental],'octave':int(n.get('oct'))}
def walk(node,staff,voice,cursor):
    kind=node.tag.split('}')[-1]
    if kind in ['note','rest','space','mRest','chord']:
        duration=F(int(node.get('dur.ppq')),division)
        if kind=='note':note(node,staff,voice,cursor,duration)
        elif kind=='chord':
            for child in node.findall('m:note',ns):note(child,staff,voice,cursor,duration)
        elif kind=='rest':actual_rests.append((staff,voice,str(cursor),str(duration)))
        elif kind!='space':raise ValueError('Unsupported whole-measure rest')
        return cursor+duration
    for child in node:cursor=walk(child,staff,voice,cursor)
    return cursor
for staff in m.findall('m:staff',ns):
    for layer in staff.findall('m:layer',ns):lane_lengths.append(str(walk(layer,staff.get('n'),layer.get('n'),F(0))))
expected_rests=[tuple(n[k]for k in ['staff','voice','onset','duration'])for n in events(xml.getroot())[2]]
assert expected==actual,(expected,actual);assert collections.Counter(expected_rests)==collections.Counter(actual_rests);assert len(actual)==11 and lane_lengths==['4']*4
added=[n for n in m.findall('.//m:note',ns)if n.get(xmlid)in actual and actual[n.get(xmlid)]['staff']=='2'and actual[n.get(xmlid)]['voice']=='5'and actual[n.get(xmlid)]['onset']=='0'];assert len(added)==1 and added[0].get('pname')=='f'and added[0].get('oct')=='2'and actual[added[0].get(xmlid)]['duration']=='1'
result={'all_passed':True,'rendered_pitched_notes':len(actual),'all_pitch_staff_voice_onset_duration_equal':True,'all_four_lanes_complete':True,'source_rest_retained':True,'new_missing_quarter_pitch_staff_voice_onset_duration_proved':True,'source_expression_placement_certified':False};(OUT/'render-verification.json').write_text(json.dumps(result,indent=2));(OUT/'render-capture.json').write_text(json.dumps({'directory':str(directory),'measure_id':m.get(xmlid)},indent=2));print(json.dumps(result))

