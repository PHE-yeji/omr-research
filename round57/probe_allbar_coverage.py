"""Diagnostic only: physical all-bar inventory, no output edits authorized."""
import collections,json,sys,time,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from probe_allbar_inventory import read as inventory
from source_staff_grid_prefix import extend
from source_grace_chord_clock import complete_lengths
from score_mapping import align
m=json.loads((ROOT/'round56/actual-complete-schumann/manifest.json').read_text());summaries=[]
for row in m['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];tokens=json.loads((case/'tokens.json').read_text());base,_=align(ET.parse(case/'source.musicxml').getroot(),tokens);start=time.time();data=inventory(g,seg,tokens,u);summ=[]
    for c in data['candidates']:
        sis=c['staff_indices'];lb,rb=c['barlines'];model=[]
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None or not lb['x']<point[0]<rb['x']:continue
            eligible=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];near=min(eligible,key=lambda j:abs(np.mean([p[1]for p in seg['staffs'][j]['points'][0]['source_lines']])-point[1]))
            if near in sis:model.append(n)
        lengths,proof=complete_lengths(c['attacks'],u)if not c['issues']else([],None)
        summary={'physical_bounds':[lb['x'],rb['x']],'staff_indices':sis,'model_measures':sorted({n['measure']for n in model}),'model_pitched':len(model),'model_graces':sum(n['grace']for n in model),'source_pitched':len(c['rows']),'source_nonheads':len(c['source_nonhead_exclusions']),'issues':c['issues'],'independent_complete_lengths':[str(l)for l,q in lengths],'source_length_proof':proof};summ.append(summary)
    (ROOT/f'round57/allbar-page{row["page"]}-diagnostic.json').write_text(json.dumps(data,indent=2));summaries.append({'page':row['page'],'seconds':time.time()-start,'bars':summ});print(json.dumps(summaries[-1],indent=2),flush=True)
(ROOT/'round57/allbar-coverage-diagnostic.json').write_text(json.dumps({'diagnostic_only':True,'candidate_not_modified':True,'reference_not_used':True,'pages':summaries},indent=2))
