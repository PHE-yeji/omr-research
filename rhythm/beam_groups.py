"""Consolidate Hough fragments using shared physical stems and scan strokes.

Hough detections are hypotheses, not a count of beams. Written duration comes
from thick parallel ink strokes at the stem, never the number of detections.
This module has no score name, pitch reference, or tuplet-ratio inference.
"""
import collections
import copy

import cv2
import numpy as np

from beam_graph import runs


def stroke_stack(gray, x, low, high, unit):
    """Read thick horizontal strokes on both sides of a possible stem.

    A short median stripe excludes the stem itself. The connected stack is
    chosen by support from the original beam hypotheses, not by a wanted count.
    """
    ya=max(0,round(low-unit));yb=min(gray.shape[0],round(high+unit))
    columns=[]
    for side in [-1,1]:
        xa=max(0,round(x+side*.28*unit));xb=min(gray.shape[1],round(x+side*.9*unit))
        xa,xb=sorted((xa,xb))
        if xb<=xa:continue
        mask=np.mean(gray[ya:yb,xa:xb]<130,axis=1)>=.72
        stripes=[{'y':ya+(a+b-1)/2,'thickness':b-a,'start':ya+a,'end':ya+b}
                 for a,b in runs(mask) if .22*unit<=b-a<=.85*unit]
        stacks=[]
        for s in stripes:
            if not stacks or s['start']-stacks[-1][-1]['end']>.65*unit:stacks.append([])
            stacks[-1].append(s)
        for stack in stacks:
            if not any(low-.35*unit<=s['y']<=high+.35*unit for s in stack):continue
            distance=min(abs(s['y']-(low+high)/2) for s in stack)/unit
            columns.append((len(stack)-.08*distance,side,stack))
    if not columns:return {'count':0,'strokes':[],'source_x':float(x)}
    _,side,stack=max(columns,key=lambda a:a[0])
    return {'count':len(stack),'strokes':stack,'sample_side':side,'source_x':float(x)}


def consolidate(image, raw):
    gray=cv2.imread(str(image),0) if not isinstance(image,np.ndarray) else image
    unit=raw['unit'];beams=raw['beams'];parent=list(range(len(beams)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    headsets=[{h for a in b['attacks'] for h in a['head_ids']} for b in beams]
    for i,b in enumerate(beams):
        if not headsets[i]:continue
        for j in range(i):
            c=beams[j]
            if not headsets[j]:continue
            if len(headsets[i]&headsets[j])<.65*min(len(headsets[i]),len(headsets[j])):continue
            lo=max(b['x_start'],c['x_start']);hi=min(b['x_end'],c['x_end'])
            if hi<=lo or abs(b['slope']-c['slope'])>.16:continue
            x=(lo+hi)/2
            if abs((b['slope']-c['slope'])*x+b['intercept']-c['intercept'])>2.1*unit:continue
            parent[find(i)]=find(j)
    components=collections.defaultdict(list)
    for i,b in enumerate(beams):components[find(i)].append(b)
    groups=[]
    for members in components.values():
        # One head may attach to many alternative Hough fits. Retain the
        # strongest actual stem path once, while preserving all raw identities.
        heads={}
        for b in members:
            for a in b['attacks']:
                for h in a['heads']:
                    if h['head_id'] not in heads or h['stem_support']>heads[h['head_id']]['stem_support']:
                        heads[h['head_id']]=copy.deepcopy(h)
        attacks=[]
        for h in sorted(heads.values(),key=lambda h:h['stem_x']):
            if not attacks or h['stem_x']-np.mean([v['stem_x'] for v in attacks[-1]])>.5*unit:attacks.append([])
            attacks[-1].append(h)
        decoded=[]
        for hh in attacks:
            x=float(np.mean([h['stem_x'] for h in hh]));ids={h['head_id'] for h in hh}
            relevant=[b for b in members if ids & {hi for a in b['attacks'] for hi in a['head_ids']}]
            ys=[b['slope']*x+b['intercept'] for b in relevant]
            stack=stroke_stack(gray,x,min(ys),max(ys),unit)
            decoded.append({'stem_x':x,'head_ids':[h['head_id'] for h in hh], 'heads':hh,
                            'physical_beam_count':stack['count'],'stroke_evidence':stack})
        if not decoded:continue
        main=max(members,key=lambda b:b['x_end']-b['x_start'])
        groups.append({**{k:main[k] for k in ['x_start','x_end','slope','intercept','thickness','sample_support']},
                       'id':len(groups),'raw_beam_ids':[b['id'] for b in members],
                       'attack_count':len(decoded),'heads':sum(len(a['head_ids']) for a in decoded),
                       'attacks':decoded,'beam_count_histogram':dict(collections.Counter(a['physical_beam_count'] for a in decoded))})
    return {'beams':groups,'unit':unit,'raw_beam_count':len(beams),
            'physical_beam_count_from_scan':True,'reference_used':False,
            'tuplet_ratio_inferred':False,'performance_duration_inferred':False}
