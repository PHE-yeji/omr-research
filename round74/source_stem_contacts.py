"""Refit a stem's actual source column before validating a complete beam.

Some older graph contacts store the drifted rail endpoint as if the whole stem
occupied that fixed x. This layer rereads vertical ink from the head to the
rail, retaining only one contiguous group of possible physical columns.
"""
import copy
import cv2
import numpy as np
from beam_graph import runs
from source_continuous_stacks import read as rails

def refine(gray,beam,unit):
    result=copy.deepcopy(beam);proofs=[]
    for attack in result['attacks']:
        columns=[]
        for head in attack['heads']:
            hx,hy=head['head_center']
            yrail=beam['slope']*hx+beam['intercept']
            side=1 if yrail<hy else -1
            lo,hi=sorted([hx+side*.08*unit,hx+side*1.1*unit])
            candidates=[]
            for xx in range(max(1,round(lo)),min(gray.shape[1]-1,round(hi))+1):
                by=beam['slope']*xx+beam['intercept']
                yy=np.arange(round(min(hy,by)),round(max(hy,by))+1)
                if not len(yy)or yy.min()<0 or yy.max()>=gray.shape[0]:continue
                path=np.any(gray[yy,xx-1:xx+2]<160,axis=1)
                support=float(np.mean(path));gap=max([b-a for a,b in runs(~path)]or[0])
                if support>=.96 and gap<=.22*unit:
                    candidates.append({'x':xx,'support':support,'max_gap_pixels':gap,
                        'source_y_bounds':[int(yy[0]),int(yy[-1])]})
            if not candidates:return None
            groups=[]
            for c in candidates:
                if not groups or c['x']>groups[-1][-1]['x']+1:groups.append([])
                groups[-1].append(c)
            if len(groups)!=1 or groups[0][-1]['x']-groups[0][0]['x']>.55*unit:return None
            x=float(np.median([c['x']for c in groups[0]]))
            proofs.append({'head_id':head['head_id'],'head_center':[hx,hy],
                'original_graph_contact_x':head.get('stem_x',attack['stem_x']),
                'actual_stem_contact_x':x,'accepted_actual_columns':groups[0],
                'source_direction':'up'if side==1 else'down',
                'source_pixels_not_modified':True})
            head['stem_x']=x;head['stem_direction']='up'if side==1 else'down'
            columns.append(x)
        if max(columns)-min(columns)>.3*unit:return None
        attack['stem_x']=float(np.mean(columns))
    proof=rails(gray,result,unit)
    if proof is None:return None
    return {'beam':result,'actual_contacts':proofs,'complete_rail_proof':proof,
            'reference_used':False,'model_clock_used':False}
