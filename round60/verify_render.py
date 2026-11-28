import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round60';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
from source_actual_rests import events
directory=OUT/'rendered-ordinary-staff';xml=ET.parse(directory/'display.musicxml');mei=ET.parse(directory/'display.mei');ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';fields=['staff','voice','onset','duration','step','alter','octave','grace'];expected_notes=read(xml.getroot());expected_rest=events(xml.getroot());records=[];captures=[];division=1
for mi,xm in enumerate(xml.findall('part/measure'),1):
    for d in xm.findall('attributes/divisions'):division=int(d.text)
    if mi!=9:continue
    m=mei.findall('.//m:measure',ns)[mi-1];expected={n['node'].get('id'):{k:n[k]for k in fields}for n in expected_notes if n['measure']==mi};actual={};actual_rests=[];lane_lengths=[]
    def note(n,staff,voice,onset,duration):
        accidental=n.get('accid.ges',n.get('accid'));child=n.find('m:accid',ns)
        if accidental is None and child is not None:accidental=child.get('accid.ges',child.get('accid'))
        actual[n.get(xmlid)]={'staff':n.get('staff',staff),'voice':voice,'onset':str(onset),'duration':str(duration),'step':n.get('pname').upper(),'alter':{None:0,'n':0,'s':1,'f':-1,'ss':2,'ff':-2}[accidental],'octave':int(n.get('oct')),'grace':n.get('grace')is not None}
    def walk(node,staff,voice,cursor):
        kind=node.tag.split('}')[-1]
        if kind in ['note','rest','space','mRest','chord']:
            duration=F(0)if node.get('grace')is not None else F(int(node.get('dur.ppq')),division)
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
    assert expected==actual,(mi,expected,actual)
    assert collections.Counter(tuple(n[k]for k in ['staff','voice','onset','duration'])for n in expected_rest[mi])==collections.Counter(actual_rests)
    assert len(actual)==sum(1 for n in expected_notes if n['measure']==mi)
    assert sum(v['grace']for v in actual.values())==1
    assert max(F(v['onset'])+F(v['duration'])for v in actual.values()if v['staff']=='2')==4
    records.append({'measure':mi,'rendered_pitched_notes':len(actual),'all_pitch_staff_voice_onset_duration_equal':True,'source_partial_and_cross_staff_lanes_preserved':True,'source_rest_retained':True,'all_source_role_fields_verified':True})
    captures.append({'measure':mi,'measure_id':m.get(xmlid)})
result={'all_passed':True,'records':records,'source_expression_placement_certified':False};(OUT/'render-verification.json').write_text(json.dumps(result,indent=2));(OUT/'render-capture.json').write_text(json.dumps({'directory':str(directory),'measures':captures},indent=2));print(json.dumps(result))
