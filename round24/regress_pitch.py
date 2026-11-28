"""Run the new source-pitch proof on all old actual source geometry."""
import argparse,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_identity_pitch import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'round24/old-regression-final');args=ap.parse_args()
OUT=args.out;OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for record in records:
    start=time.time();name=record['case'];folder=OUT/name;folder.mkdir(exist_ok=True)
    try:
        old=Path(record['candidate']).parent;geom=json.loads((old/'input-geometry.json').read_text());c=Path(geom['case']);s=json.loads(Path(geom['segmentation']).read_text());b=json.loads(Path(geom['current_detector_beams']).read_text());sp=json.loads((old/'source-events.json').read_text())['octave_spans'];p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,Path(record['candidate']),folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));row={'case':name,'proposals':len(p['proposals']),'applied':len(a['changes']),'changes':[{'measure':v['measure'],'token':v['token_index'],'head':v['head_id'],'from':v['old_pitch'],'to':[v['new_step'],v['new_alter'],v['new_octave']]}for v in a['changes']],'candidate':str(folder/'candidate.musicxml')}
    except Exception as error:row={'case':name,'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(records),'whole_page_accuracy_claimed':False},indent=2))
