"""Image-supported chord decisions before the owning writer's rhythm decoder.

Raw detections are hypotheses. Only complete filled body/common-stem evidence,
actual clef/ruler pitch and matching written source values establish a chord.
No score names, expected sequences or manually transcribed references are read.
"""
import collections
import hashlib
import json
import sys
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round82'),str(ROOT/'round81'),str(ROOT/'round74'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round73/copisteria-source/src')]
from source_filled_faint_stem_cluster import read as cluster_reader
from source_faint_values import read as value_reader
from source_actual_line_clef import read as clef_reader
from source_consensus_ruler_pitch import read as pitch_reader
from octave_lines import staff_lines
from copisteria import write
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def plan(case,gray=None,token_override=None,required_symbols=None):
    case=Path(case);folder=f'{case.parent.name}/{case.name}';source=case/'source.png';segfile=ROOT/'round72/homr-first-v1'/folder/'segmentation.json'
    overridden=gray is not None or token_override is not None
    if gray is None:gray=cv2.imread(str(source),0)
    layout=load(case/'layout.json');seg=load(segfile);tokens=token_override if token_override is not None else load(case/'source.reading.json')['tokens']
    groups=collections.defaultdict(list)
    for i,s in enumerate(layout['syms']):
        r=tokens.get(str(i),{});cls=r.get('cls',{}).get('v','')
        if not cls.startswith('note_')or r.get('real',{}).get('p',0)<.95 or s.get('staff',-1)<0:continue
        if cls[5:]not in ['quarter','eighth','16th']or r.get('grace',{}).get('v')!='none'or r.get('tup',{}).get('v')!='none':continue
        if r.get('onset')is None or r.get('onset_p',0)<.95:continue
        groups[s['staff'],s['bar'],r['voice']['v'],round(float(r['onset']),6),cls,r['dots']['v']].append((i,s,r))
    proposals=[];review=[]
    for key,records in groups.items():
        if len(records)<2:continue
        if required_symbols is not None and not any(i in required_symbols for i,s,r in records):continue
        si,bar,voice,onset,cls,dots=key;st=layout['staves'][si];xs=[(s['box'][0]+s['box'][2])/2 for i,s,r in records];x=float(np.mean(xs));possible=[]
        for physical,staff in enumerate(seg['staffs']):
            ys=staff_lines(staff,x);u=float(np.median(np.diff(ys)))
            if max(abs(ys[0]-st['y0']),abs(ys[-1]-st['y1']))<.5*u:possible.append((physical,staff,u))
        if len(possible)!=1:continue
        physical,staff,u=possible[0]
        if max(xs)-min(xs)>.25*u:continue
        boxes=[s['box']for i,s,r in records];q=[min(b[0]for b in boxes),min(b[1]for b in boxes),max(b[2]for b in boxes),max(b[3]for b in boxes)]
        blob={'center':[(q[0]+q[2])/2,(q[1]+q[3])/2],'size':[q[2]-q[0],q[3]-q[1]]}
        proof=cluster_reader(gray,blob,staff,u)
        entry={'symbols':[i for i,s,r in records],'source_staff':si,'bar':bar,'stage':proof.get('reason','source-cluster')};review.append(entry)
        if not proof['accepted']or len(proof['bodies'])!=len(records):continue
        clefs=[s for s in layout['syms']if s.get('staff')==si and s['cls'].startswith('clef_')and s['box'][0]<x]
        if len(clefs)!=1:continue
        c=clefs[0];b=c['box'];cp=clef_reader(gray,staff,[(b[0]+b[2])/2,(b[1]+b[3])/2])
        if not cp.get('accepted')or c['cls']!=f"clef_{cp['sign']}{cp['line']}":continue
        if any(s.get('staff')==si and s.get('bar')==bar and s['cls'].startswith(('tuplet','octave'))for s in layout['syms']):continue
        bodies=[];used=set();up=proof['actual_common_stem']['direction']=='up'
        for body in proof['bodies']:
            h=body['head'];options=[]
            for i,s,r in records:
                b=s['box'];p=[(b[0]+b[2])/2,(b[1]+b[3])/2]
                if np.linalg.norm(np.asarray(h['center'])-p)<.35*u:options.append((i,s,r))
            if len(options)!=1:break
            i,s,r=options[0]
            if i in used:break
            pp=pitch_reader(gray,h,staff,(cp['sign'],cp['line'],cp['octave_change']),cp['unit'])
            vv=value_reader(gray,h,staff,u,up,cls[5:],int(dots))
            if pp is None or vv is None:break
            step,octave='CDEFGAB'[pp['index']%7],pp['index']//7
            predicted=write._pitch(f"{cp['sign']}{cp['line']}",r['pos']['v'])
            if predicted!=(step,octave):break
            bodies.append({'symbol':i,'head':h,'shape':body['shape'],'source_pitch':pp,'source_value':vv,'step':step,'octave':octave,'old_chord_score':r.get('chord',0)})
            used.add(i)
        if len(bodies)!=len(records):continue
        roots=[b for b in bodies if b['old_chord_score']<=.5]
        root=min(roots or bodies,key=lambda b:b['source_pitch']['index'])
        changes=[{'symbol':b['symbol'],'old_chord_score':b['old_chord_score'],'new_chord':b['symbol']!=root['symbol']}for b in bodies if(b['old_chord_score']>.5)!=(b['symbol']!=root['symbol'])]
        entry['stage']='accepted'
        proposals.append({'source_staff':si,'bar':bar,'voice':voice,'raw_onset':onset,'type':cls[5:],'dots':dots,'root_symbol':root['symbol'],
            'member_symbols':[b['symbol']for b in bodies if b['symbol']!=root['symbol']],'changes':changes,'bodies':bodies,
            'source_cluster':proof,'source_clef':cp,'physical_staff':physical,'unit':u,'raw_source_union_box':q,
            'binary_writer_override_is_not_model_confidence':True,'reference_used':False})
    inputs=[source,case/'layout.json',case/'source.reading.json',segfile,ROOT/'round81/source_faint_stem.py',ROOT/'round81/source_filled_faint_stem_cluster.py',ROOT/'round82/source_faint_values.py',Path(__file__).resolve()]
    return {'case':str(case.resolve()),'proposals':proposals,'review':review,'counterexample_source_override':overridden,
        'inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs],'reference_used':False,'whole_score_perfect_support_verified':False}
