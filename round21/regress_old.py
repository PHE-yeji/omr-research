"""Probe this experimental module on the 33 existing actual source pages."""
import hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round21'))
from measured_backbone import plan,apply
OUT=ROOT/'round21/old-page-regression';OUT.mkdir(exist_ok=True)
old=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for record in old:
    start=time.time();folder=Path(record['candidate']).parent;geom=json.loads((folder/'input-geometry.json').read_text());c=Path(geom['case']);s=json.loads(Path(geom['segmentation']).read_text());b=json.loads(Path(geom['current_detector_beams']).read_text());g=json.loads((folder/'source-events.json').read_text());out=OUT/record['case'];out.mkdir(exist_ok=True)
    try:
        p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,g['octave_spans'],ROOT/'accidental-cnn/experiment3/model.pt');(out/'plan.json').write_text(json.dumps(p,indent=2))
        row={'case':record['case'],'proposals':[{'part':v['part'],'measure':v['measure'],'roles_before':v['baseline_roles'],'roles_after':v['output_roles']}for v in p['proposals']],'candidate_before_sha256':hashlib.sha256(Path(record['candidate']).read_bytes()).hexdigest()}
        if p['proposals']:
            a=apply(p,Path(record['candidate']),out/'candidate.musicxml');row['audit']=a;row['needs_source_review']=True
        else:row['no_proposed_changes']=True
    except Exception as e:
        row={'case':record['case'],'error':repr(e)};(out/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True)
(OUT/'results.json').write_text(json.dumps({'pages':len(rows),'rows':rows,'new_module_actually_executed':True,'whole_page_accuracy_claimed':False,'production_integrated':False},indent=2))
