"""Actual production scheduling on redetected source geometry of all old pages.

The source-only detector run supplies cached geometry, never score answers.
The wrapper's detector/lobe modules are compared to those exact source stages.
"""
import hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_mixed_attack_clock import plan,apply
OUT=ROOT/'round22/production-old-regression';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());rows=[]
for src,dst in [('chord_lobes.py','source_chord_lobes.py'),('beam_identity_pitch.py','source_beam_identity_pitch.py'),('flag_values.py','source_flag_values.py'),('mixed_attack_clock.py','source_mixed_attack_clock.py')]:
    expected=(ROOT/'round22'/src).read_text(encoding='utf-8').replace('from beam_identity_pitch import','from source_beam_identity_pitch import').replace('from flag_values import','from source_flag_values import');assert expected==(ROOT/'rhythm'/dst).read_text(encoding='utf-8')
for record in records:
    start=time.time();name=record['case'];folder=OUT/name;folder.mkdir(exist_ok=True);cache=ROOT/'round22/old-regression'/name
    # This exact prior source-redetection job is live during initial stages.
    # A missing output never causes it to be restarted or synthesized.
    deadline=time.monotonic()+180
    while not(cache/'beams.json').exists():
        if time.monotonic()>deadline:raise RuntimeError('Source-redetection output missing: '+name)
        time.sleep(2)
    try:
        old=Path(record['candidate']).parent;geom=json.loads((old/'input-geometry.json').read_text());c=Path(geom['case']);s=json.loads((cache/'segmentation.json').read_text());b=json.loads((cache/'beams.json').read_text());sp=json.loads((old/'source-events.json').read_text())['octave_spans'];p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(folder/'plan.json').write_text(json.dumps(p,indent=2));row={'case':name,'proposals':[{'measure':v['measure'],'before':v['baseline_roles'],'after':v['output_roles']}for v in p['proposals']],'actual_source_pixels':True,'production_scheduler_used':True,'input_candidate_sha256':hashlib.sha256(Path(record['candidate']).read_bytes()).hexdigest()}
        if p['proposals']:apply(p,Path(record['candidate']),folder/'candidate.musicxml');row['needs_source_review']=True
    except Exception as error:row={'case':name,'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(records),'production_integrated':True,'whole_page_accuracy_claimed':False},indent=2))
