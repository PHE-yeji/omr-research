"""New group/flag readers on actual redetected geometry of the old 33 pages."""
import hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round23'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from mixed_attack_clock import plan,apply
OUT=ROOT/'round23/old-regression';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for record in records:
    start=time.time();name=record['case'];folder=OUT/name;folder.mkdir(exist_ok=True)
    try:
        old=Path(record['candidate']).parent;geom=json.loads((old/'input-geometry.json').read_text());case=Path(geom['case']);cache=ROOT/'round22/old-regression'/name;s=json.loads((cache/'segmentation.json').read_text());b=json.loads((cache/'beams.json').read_text());sp=json.loads((old/'source-events.json').read_text())['octave_spans'];p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(folder/'plan.json').write_text(json.dumps(p,indent=2));row={'case':name,'proposals':[{'measure':v['measure'],'before':v['baseline_roles'],'after':v['output_roles']}for v in p['proposals']],'actual_source_pixels_read':True}
        if p['proposals']:apply(p,Path(record['candidate']),folder/'candidate.musicxml');row['needs_source_review']=True
    except Exception as error:row={'case':name,'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(records),'whole_page_accuracy_claimed':False},indent=2))
