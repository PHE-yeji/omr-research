"""Read-only instrument owning native rhythm/chop path and prove exact replay."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round73/copisteria-source/src')]
from copisteria_replay import reading
from copisteria import write
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
case=ROOT/'round73/copisteria-first-v1/jiewo/page-05';rd=reading(case);targets={160,246};trace=[]
fields=['si','x','kind','step','octave','alter','typ','dots','voice','chord','grace','dur','onset','onset_p','tup']
dump=lambda evs:[{k:str(getattr(e,k))for k in fields}for e in evs]
oldvoices,oldchop=write._voices,write._chop
def voices(evs,*args,**kwargs):
    selected=any(e.si in targets for e in evs);before=dump(evs)if selected else None
    out=oldvoices(evs,*args,**kwargs)
    if selected:trace.append({'stage':'voices','kwargs':{k:str(v)for k,v in kwargs.items()if k!='score'},'before':before,'after':{str(k):dump(v)for k,v in out.items()}})
    return out
def chop(evs,cut):
    selected=any(e.si in targets for e in evs);before=dump(evs)if selected else None
    out=oldchop(evs,cut)
    if selected:trace.append({'stage':'chop','cut':str(cut),'before':before,'after':dump(out)})
    return out
try:
    write._voices,write._chop=voices,chop
    xml=write.write(rd)
finally:write._voices,write._chop=oldvoices,oldchop
assert ET.tostring(ET.fromstring(xml))==ET.tostring(ET.parse(case/'source.musicxml').getroot())
result={'case':str(case),'targets':sorted(targets),'owning_writer_replay_exact':True,'trace':trace,'diagnostic_only':True}
(ROOT/'round81/native-jiewo-p5-suppression-trace-v1.json').write_text(json.dumps(result,indent=2))
for r in trace[-5:]:
    print(r['stage'],r.get('cut',r.get('kwargs')))
    print('before',[(e['si'],e['x'],e['kind'],e['typ'],e['chord'],e['onset'],e['dur'])for e in r['before']])
    print('after',r['after']if r['stage']=='voices'else[(e['si'],e['x'],e['kind'],e['onset'],e['dur'])for e in r['after']])
