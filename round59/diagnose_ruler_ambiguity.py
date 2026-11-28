"""Source-only diagnostic; do not replace the frozen owning ruler reader."""
import itertools,json,numpy as np
from pathlib import Path
OUT=Path(__file__).resolve().parent
data=json.loads((OUT/'remaining-head-diagnosis/results.json').read_text());records=[]
for r in data['rows']:
    candidates=[]
    for search in r['long_line_searches']:
        runs=[]
        for yy in search['rows_at85percent_max']:
            if not runs or yy>runs[-1][-1]+1:runs.append([])
            runs[-1].append(yy)
        candidates.append([float(np.mean(v))for v in runs if len(v)-1<=.3*r['unit']])
    solutions=[]
    for values in itertools.product(*candidates):
        step,origin=np.polyfit(np.arange(5),values,1);global_error=max(abs(v-(origin+j*step))for j,v in enumerate(values))
        if not .9*r['unit']<step<1.1*r['unit']or global_error>.15*r['unit']:continue
        held=[]
        for omit in range(5):
            train=[j for j in range(5)if j!=omit];ss,oo=np.polyfit(train,[values[j]for j in train],1);held.append(abs(values[omit]-(oo+ss*omit)))
        solutions.append({'lines':values,'global_fit_max_error':float(global_error),'each_line_predicted_from_other_four_errors':held,'other_four_independent_prediction_gate':bool(max(held)<=.15*r['unit'])})
    records.append({'head_id':r['head_id'],'old_ruler_accepted':r['measured_lines']is not None,'original_candidate_count':len(solutions),'each_line_independently_agreeing_solutions':sum(s['other_four_independent_prediction_gate']for s in solutions),'solutions':solutions})
result={'records':records,'reference_used':False,'inference_not_modified':True,'diagnostic_is_not_new_recognition_certification':True}
(OUT/'remaining-ruler-ambiguity-diagnosis.json').write_text(json.dumps(result,indent=2));print(json.dumps([{k:r[k]for k in ['head_id','old_ruler_accepted','original_candidate_count','each_line_independently_agreeing_solutions']}for r in records],indent=2))
