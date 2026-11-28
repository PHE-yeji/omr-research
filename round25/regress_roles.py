"""Run the source-only held-stem role reader against the existing 33 pages."""
import argparse,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round25'))
from independent_stem_roles import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'round25/old-regression');args=ap.parse_args();OUT=args.out;OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for record in records:
    start=time.time();name=record['case'];folder=OUT/name;folder.mkdir(exist_ok=True)
    try:
        old=Path(record['candidate']).parent;geom=json.loads((old/'input-geometry.json').read_text());c=Path(geom['case']);s=json.loads(Path(geom['segmentation']).read_text());b=json.loads(Path(geom['current_detector_beams']).read_text());sp=json.loads((old/'source-events.json').read_text())['octave_spans'];p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,sp);(folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,Path(record['candidate']),folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));row={'case':name,'proposals':len(p['proposals']),'applied':len(a['changes']),'changes':[{k:v[k]for k in ['measure','token_index','pitch','onset','old_duration','new_duration']}for v in a['changes']],'candidate':str(folder/'candidate.musicxml'),'byte_identical':Path(record['candidate']).read_bytes()==(folder/'candidate.musicxml').read_bytes()}
    except Exception as error:row={'case':name,'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(records),'whole_page_accuracy_claimed':False},indent=2))
