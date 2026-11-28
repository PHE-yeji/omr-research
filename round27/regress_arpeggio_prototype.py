"""Source-only arpeggio prototype on all old pages; no production integration."""
import json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round27'))
from arpeggio_notation_prototype import plan,apply
OUT=ROOT/'round27/arpeggio-old-regression';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for r in records:
    folder=OUT/r['case'];folder.mkdir(exist_ok=True);start=time.time()
    try:
        old=Path(r['candidate']).parent;geom=json.loads((old/'input-geometry.json').read_text());c=Path(geom['case']);s=json.loads(Path(geom['segmentation']).read_text());b=json.loads(Path(geom['current_detector_beams']).read_text());sp=json.loads((old/'source-events.json').read_text())['octave_spans'];p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,sp);(folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,Path(r['candidate']),folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));row={'case':r['case'],'proposals':len(p['proposals']),'applied':len(a['changes']),'changes':a['changes'],'not_applied':a['not_applied'],'candidate':str(folder/'candidate.musicxml'),'byte_identical':Path(r['candidate']).read_bytes()==(folder/'candidate.musicxml').read_bytes()}
    except Exception as error:row={'case':r['case'],'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(records),'prototype_only':True,'whole_score_accuracy_claimed':False},indent=2))
