"""Control notation/grace playback without changing production candidates."""
import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round27/grace-import-controls';OUT.mkdir(exist_ok=True)
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns)
paths={'reference':ROOT/'round20/new-work/evaluation-only-last-page.musicxml','candidate':ROOT/'round27/clock-v1/candidate.musicxml'};rows=[]
for tempo in [None,40,120]:
    for name,path in paths.items():
        root=ET.fromstring(ns['excerpt'](path,1,False));m=root.find('part/measure')
        if tempo is not None:
            for p in root.iter():
                for c in list(p):
                    if c.tag=='sound'and c.get('tempo'):p.remove(c)
            sound=ET.Element('sound',tempo=str(tempo));m.insert(1,sound)
        xml=ET.tostring(root,encoding='unicode');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml);mei=kit.getMEI();tag=name+'-'+str(tempo);(OUT/(tag+'.mei')).write_text(mei,encoding='utf-8');(OUT/(tag+'.musicxml')).write_text(xml,encoding='utf-8');events,graces=ns['read'](xml)
        nsmei={'m':'http://www.music-encoding.org/ns/mei'};mr=ET.fromstring(mei);gn=mr.find('.//m:note[@grace]',nsmei);n1=next(n for n in mr.findall('.//m:note',nsmei)if n is not gn);rows.append({'name':name,'control_tempo':tempo,'timed':sorted([(p,str(t),str(d),c)for (p,t,d),c in events.items()]),'mei_grace':gn.attrib,'first_timed_mei':n1.attrib,'actual_grace_pitches':graces})
(OUT/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'name':r['name'],'tempo':r['control_tempo'],'first_pitch61':[(p,t,d,c)for p,t,d,c in r['timed']if p==61],'mei_grace':r['mei_grace']}for r in rows],indent=2))
