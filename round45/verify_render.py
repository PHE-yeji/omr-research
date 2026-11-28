import json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(OUT),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read as temporal
from source_actual_rests import events
ns={'m':'http://www.music-encoding.org/ns/mei'};xmlid='{http://www.w3.org/XML/1998/namespace}id';results=[];captures=[]
for page,mi,label in [(1,14,14),(2,4,22)]:
    directory=OUT/f'rendered-page{page}';display=ET.parse(directory/'display.musicxml');mei=ET.parse(directory/'display.mei');measure=mei.findall('.//m:measure',ns)[mi-1];division=int(display.findtext('part/measure/attributes/divisions'));notes=[n for n in temporal(display.getroot())if n['measure']==mi]
    fields=['staff','voice','onset','duration','step','alter','octave'];expected={n['node'].get('id'):{k:n[k]for k in fields}for n in notes};actual={};rests=[]
    for staff in measure.findall('m:staff',ns):
        for layer in staff.findall('m:layer',ns):
            cursor=F(0)
            for node in layer.iter():
                kind=node.tag.split('}')[-1]
                if kind not in ['note','rest','space','mRest']or node.get('dur.ppq')is None:continue
                duration=F(int(node.get('dur.ppq')),division)
                if kind=='note':
                    accidental=node.get('accid.ges',node.get('accid'));child=node.find('m:accid',ns)
                    if accidental is None and child is not None:accidental=child.get('accid.ges',child.get('accid'))
                    actual[node.get(xmlid)]={'staff':node.get('staff',staff.get('n')),'voice':layer.get('n'),'onset':str(cursor),'duration':str(duration),'step':node.get('pname').upper(),'alter':{None:0,'n':0,'s':1,'f':-1,'ss':2,'x':2,'ff':-2}[accidental],'octave':int(node.get('oct'))}
                elif kind in ['rest','mRest']:rests.append((node.get('staff',staff.get('n')),layer.get('n'),str(cursor),str(duration),node.get('dur')))
                cursor+=duration
    assert expected==actual,[(k,v,actual.get(k))for k,v in expected.items()if v!=actual.get(k)]
    if label==14:assert rests==[]
    else:assert set(rests)=={('2','1','0','1/4','16'),('2','3','0','1','4')},rests
    results.append({'source_label':label,'rendered_notes':len(notes),'all_note_fields_and_clocks_preserved':True,'actual_rendered_rests':rests,'whole_layout_certified':False});captures.append({'source_label':label,'directory':str(directory),'measure_id':measure.get(xmlid)})
(OUT/'render-verification.json').write_text(json.dumps({'all_passed':True,'results':results},indent=2));(OUT/'render-captures.json').write_text(json.dumps(captures,indent=2));print(json.dumps(results,indent=2))
