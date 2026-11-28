"""Inspect the existing source-only beam proof; no recognition edits."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import source_clock
source=(ROOT/'rhythm/source_clock.py').read_text(encoding='utf-8');start=source.index('def plan(');stop=source.index('    waits=trace(voices);proposals=[];review=[]',start)
code=source[start:stop].replace('def plan(','def inspect_inventory(',1)+'    return {"notes":notes,"assignments":assignments,"bytoken":bytoken,"source_beams":source_beams,"unit":unit,"stats":stats,"events":events,"waits":trace(voices)}\n'
namespace=dict(vars(source_clock));exec(compile(code,'source-inventory-probe.py','exec'),namespace)
run=ROOT/'round34/unseen-new-work/first-inference';case=run/'baseline/page-01';folder=run/'page-01';seg=json.loads((folder/'augmented-segmentation.json').read_text());beams=json.loads((folder/'beam-graph.json').read_text());data=namespace['inspect_inventory'](case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams)
rows=[]
for wait in data['waits']:
    mi=wait['measure'];rows.append({'wait':wait,'source_beams':[b for b in data['source_beams']if b['measure']==mi],'assigned_notes':[{'ordinal':i,**{k:n[k]for k in ['measure','staff','voice','step','alter','octave','onset','duration','clef']},'token':n['token'],'head':data['assignments'].get(i)}for i,n in enumerate(data['notes'])if n['measure']==mi]})
(OUT/'source-clock-inventory.json').write_text(json.dumps({'rows':rows,'unit':data['unit']},indent=2));print(json.dumps([{'measure':r['wait']['measure'],'wait':r['wait'],'groups':[{k:b[k]for k in ['beam_id','staff_index','position','tokens','start','end','head_centers']}for b in r['source_beams']]}for r in rows],indent=2))
