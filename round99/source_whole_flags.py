"""Prove missing native chord flags for adjacent stemless whole heads."""
import collections
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from whole_shapes import ROOT,whole_body,owning

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def grouped_region(segmentation,boxes,unit):
    union=[min(b[0]for b in boxes),min(b[1]for b in boxes),max(b[2]for b in boxes),max(b[3]for b in boxes)]
    center=np.array([(union[0]+union[2])/2,(union[1]+union[3])/2])
    matches=[]
    for index,region in enumerate(segmentation['heads']):
        x,y=region['center'];w,h=region['size']
        if np.linalg.norm(np.array([x,y])-center)>=.5*unit:
            continue
        box=[x-w/2,y-h/2,x+w/2,y+h/2]
        coverage=[max(0,min(box[2],b[2])-max(box[0],b[0]))*
                  max(0,min(box[3],b[3])-max(box[1],b[1]))/((b[2]-b[0])*(b[3]-b[1]))for b in boxes]
        if min(coverage)>=.35:
            matches.append(dict(id=index,region=region,source_body_coverage=coverage))
    return matches[0]if len(matches)==1 else None

def plan(case, segmentation, gray=None, token_override=None):
    case,segmentation=map(Path,[case,segmentation])
    layout=load(case/'layout.json');seg=load(segmentation)
    tokens=token_override if token_override is not None else load(case/'source.reading.json')['tokens']
    if gray is None:
        gray=cv2.imread(str(case/'source.png'),0)
    groups=collections.defaultdict(list)
    for s in layout['syms']:
        r=tokens.get(str(s['i']),{})
        if s['staff']<0 or r.get('real',{}).get('p',0)<.95 or r.get('cls',{}).get('v')!='note_whole' or r['cls']['p']<.98:
            continue
        if r.get('dots',{}).get('v')!=0 or r.get('grace',{}).get('v')!='none' or r.get('tup',{}).get('v')!='none' or r.get('onset_p',0)<.95:
            continue
        groups[s['staff'],s['bar'],r['voice']['v'],round(r['onset'],6)].append(s)
    proposals=[]
    for (staff_id,bar,voice,onset),notes in groups.items():
        if len(notes)!=2 or any(tokens[str(n['i'])].get('chord',0)>.5 for n in notes):
            continue
        root,member=sorted(notes,key=lambda n:(n['box'][0]+n['box'][2])/2)
        staff=layout['staves'][staff_id];unit=staff['sp']
        a,b=root['box'],member['box'];ax,ay=(a[0]+a[2])/2,(a[1]+a[3])/2;bx,by=(b[0]+b[2])/2,(b[1]+b[3])/2
        pa,pb=[tokens[str(n['i'])]['pos']for n in [root,member]]
        if min(pa['p'],pb['p'])<.98 or abs(pa['v']-pb['v'])!=1:
            continue
        if not 1.5*unit<abs(ax-bx)<2.25*unit or not .3*unit<abs(ay-by)<.75*unit:
            continue
        bodies=[whole_body(gray,n,staff)for n in [root,member]]
        if any(b is None for b in bodies):
            continue
        lines=[b['actual_line_proof']['lines'][:5]for b in bodies]
        if max(abs(x-y)for x,y in zip(*lines))>.15*unit:
            continue
        spacing=float(np.median(np.diff(lines[0])));mid=float(lines[0][2])
        if any(abs((mid-y)/(spacing/2)-p['v'])>.25 for y,p in [(ay,pa),(by,pb)]):
            continue
        context=owning.source_context(layout,tokens,staff_id,bar,min(ax,bx))
        independent=grouped_region(seg,[a,b],unit)
        if context is None or independent is None:
            continue
        proposals.append(dict(root_symbol=root['i'],member_symbol=member['i'],source_staff=staff_id,
            source_bar=bar,voice=voice,raw_onset=onset,type='whole',dots=0,unit=unit,
            source_bodies=bodies,source_positions=[pa,pb],source_context=context,
            independent_group_region=independent,
            changes=[dict(symbol=member['i'],old_chord_score=tokens[str(member['i'])].get('chord',0),new_chord=True)],
            raw_scores_and_boxes_unchanged=True,binary_writer_override_is_not_model_confidence=True,reference_used=False))
    inputs=[case/'source.png',case/'layout.json',case/'source.reading.json',segmentation]
    return dict(proposals=proposals,review=[],inputs=[dict(path=str(p.resolve()),sha256=sha(p))for p in inputs],
                historical_geometry_or_candidates_used=False,manual_transcription_used=False)
