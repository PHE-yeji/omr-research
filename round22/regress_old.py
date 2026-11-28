"""Actual old source pages through new lobe detection, redetection and clock."""
import json,sys,time,traceback
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from chord_lobes import augment
from beam_graph import detect
from beam_groups import consolidate
from mixed_attack_clock import plan,apply
OUT=ROOT/'round22/old-regression';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for record in records:
    start=time.time();name=record['case'];folder=OUT/name;folder.mkdir(exist_ok=True)
    try:
        old=Path(record['candidate']).parent;geom=json.loads((old/'input-geometry.json').read_text());c=Path(geom['case']);s=json.loads(Path(geom['segmentation']).read_text());b=json.loads(Path(geom['current_detector_beams']).read_text());sp=json.loads((old/'source-events.json').read_text())['octave_spans'];gray=cv2.imread(str(c/'source.png'),0)
        seg=augment(gray,s,b['unit']);raw=detect(gray,seg);bb=consolidate(gray,raw);p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,bb,sp,ROOT/'accidental-cnn/experiment3/model.pt');(folder/'plan.json').write_text(json.dumps(p,indent=2));(folder/'segmentation.json').write_text(json.dumps(seg,indent=2));(folder/'beams.json').write_text(json.dumps(bb,indent=2));row={'case':name,'lobe_groups':len(seg['chord_lobe_recovery']['proposals']),'proposals':[{'measure':v['measure'],'before':v['baseline_roles'],'after':v['output_roles']}for v in p['proposals']]}
        if p['proposals']:apply(p,Path(record['candidate']),folder/'candidate.musicxml');row['needs_source_review']=True
    except Exception as error:row={'case':name,'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(records),'production_integrated':False,'whole_page_accuracy_claimed':False},indent=2))
