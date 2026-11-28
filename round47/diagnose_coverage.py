import json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round47';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_paired_clock import physical_bars
from octave_lines import staff_lines
records=[]
for page in[1,2]:
    case=OUT/f'first-inference/baseline/page-{page:02}';folder=OUT/f'first-inference/page-{page:02}';seg=json.loads((case/'segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);u=json.loads((folder/'beam-graph.json').read_text())['unit'];tokens=json.loads((case/'tokens.json').read_text());systems=[]
    for si in range(0,len(seg['staffs']),2):
        upper,lower=seg['staffs'][si:si+2];left=min(p['source_lines'][0][0]for p in upper['points']);right=max(p['source_lines'][0][0]for p in upper['points']);bars=physical_bars(g,upper,lower,(left+right)/2,u);groups=[]
        for b in bars:
            if groups and b['x']-groups[-1][-1]['x']<1.2*u:groups[-1].append(b)
            else:groups.append([b])
        xs=[float(np.mean([b['x']for b in group]))for group in groups];center=(np.mean(staff_lines(upper,(left+right)/2))+np.mean(staff_lines(lower,(left+right)/2)))/2;systems.append({'staff_indices':[si,si+1],'source_y':float(center),'upper_detected_start':left,'lower_detected_start':min(p['source_lines'][0][0]for p in lower['points']),'proved_vertical_barlines':bars,'distinct_bar_columns':xs,'intervals':[{'left':a,'right':b,'note_tokens':[]}for a,b in zip(xs,xs[1:])]})
    for pi,voice in enumerate(tokens):
        for ti,t in enumerate(voice):
            point=t.get('image_coordinates')
            if not point or not t['rhythm'].startswith('note'):continue
            system=min(systems,key=lambda s:abs(s['source_y']-point[1]));matches=[(i,b)for i,b in enumerate(system['intervals'])if b['left']<point[0]<b['right']]
            if len(matches)==1:matches[0][1]['note_tokens'].append({'part':pi+1,'token':ti,'point':point,'rhythm':t['rhythm'],'pitch':t['pitch']})
    records.append({'page':page,'systems':systems,'distinct_physical_measure_intervals':sum(len(s['intervals'])for s in systems),'empty_note_token_intervals':[(i,j)for i,s in enumerate(systems)for j,b in enumerate(s['intervals'])if not b['note_tokens']]})
result={'reference_not_used':True,'page_records':records,'all_distinct_physical_intervals':sum(r['distinct_physical_measure_intervals']for r in records),'token_attention_not_exact_notehead_ownership':True,'source_geometry_diagnosis_not_accuracy_rescore':True};(OUT/'source-coverage-diagnosis.json').write_text(json.dumps(result,indent=2));print(json.dumps({'physical_intervals':result['all_distinct_physical_intervals'],'pages':[{'page':r['page'],'physical_intervals':r['distinct_physical_measure_intervals'],'empty_note_token_intervals':r['empty_note_token_intervals'],'per_system_token_counts':[[len(b['note_tokens'])for b in s['intervals']]for s in r['systems']]}for r in records]},indent=2))
