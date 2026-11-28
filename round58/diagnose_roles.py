import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_mixed_lobes import fit,augment
from source_competing_staff_shapes import read as shapes
from source_backbone_values import stem
from source_quantized_clock import value
from source_flag_anchored import read as flag
from source_shared_clock import physical_roles,source_dots,open_value
from sloped_stacks import read as stack
from source_staff_grid_prefix import extend
from octave_lines import staff_lines
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];out=[]
for hid in [96,113,146,109,117,154]:
    h=seg['heads'][hid];x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));staff=seg['staffs'][si];matches=shapes(g,h,staff,u);bodies=[]
    for sh in matches:
        if not sh['accepted']:continue
        hh={'center':sh['center'],'size':sh['size']};ss=[s for up in [True,False]if(s:=stem(g,hh,u,up))is not None];bodies.append({'shape':sh,'head':hh,'stems':ss,'dots':source_dots(g,hh,u),'open_value':open_value(g,hh,u),'physical_roles':physical_roles(g,hh,staff,u),'generic_value':value(g,hh,staff,u),'stacks':[stack(g,s['x'],s['free_y'],0,u)for s in ss]})
    oldfit=fit(g,h,staff,u);aug=augment(g,{'heads':[h],'staffs':[staff]},u)
    out.append({'head_id':hid,'original':h,'staff_index':si,'bodies':bodies,'old_fit':oldfit,'old_augmented_count':len(aug['heads'])});print(json.dumps({'head_id':hid,'old_augmented_count':len(aug['heads']),'bodies':[{'kind':b['shape']['kind'],'center':b['head']['center'],'stems':b['stems'],'generic_value':b['generic_value'],'stacks':b['stacks']}for b in bodies]},indent=2),flush=True)
(ROOT/'round58/role-diagnosis.json').write_text(json.dumps(out,indent=2))
