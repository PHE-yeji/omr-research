"""Recover double-note tremolos only from current source pixels and readings."""
import copy
import collections
import json
import sys
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))


def _runs(mask):
    result=[]
    for i,hit in enumerate(mask):
        if hit:
            if not result or i!=result[-1][-1]+1:result.append([])
            result[-1].append(i)
    return result


def floating_strokes(gray,box,u):
    x0,y0,x1,y1=map(float,box);width=x1-x0
    if not 3*u<width<18*u or not .5*u<y1-y0<5*u:return None
    xa,ya=max(0,int(x0-.25*u)),max(0,int(y0-.3*u))
    xb,yb=min(gray.shape[1],int(x1+.25*u)+1),min(gray.shape[0],int(y1+.3*u)+1)
    crop=gray[ya:yb,xa:xb];ink=(crop<140).astype('uint8')*255
    lines=cv2.HoughLinesP(ink,1,np.pi/720,threshold=max(12,round(width*.28)),minLineLength=round(width*.65),maxLineGap=round(.3*u))
    if lines is None:return None
    slopes=[float((d-b)/(c-a))for a,b,c,d in lines[:,0]if abs(c-a)>.5*width and .04<abs((d-b)/(c-a))<.5]
    if len(slopes)<3:return None
    slope=float(np.median(slopes));center=(x0+x1)/2
    xs=np.linspace(x0+.12*width,x1-.12*width,max(25,round(width*.76)))
    ys=np.arange(round(y0-u),round(y1+u)+1)
    xx=np.tile(xs,(len(ys),1)).astype('float32')
    yy=(ys[:,None]+slope*(xs-center)[None,:]).astype('float32')
    pixels=cv2.remap(gray,xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=255)
    support=np.mean(pixels<140,axis=1)
    runs=_runs(support>=.92)
    stripes=[dict(center_y=float(ys[0]+np.mean(run)),thickness=len(run),support=float(np.min(support[run])),sample_ys=[int(ys[run[0]]),int(ys[run[-1]])])for run in runs if .18*u<=len(run)<=.85*u]
    if not 1<=len(stripes)<=4:return None
    if any(not .45*u<b['center_y']-a['center_y']<1.3*u for a,b in zip(stripes,stripes[1:])):return None
    if any(len(run)>.85*u for run in runs):return None
    return dict(count=len(stripes),stripes=stripes,slope=slope,actual_sample_x_bounds=[float(xs[0]),float(xs[-1])],source_beam_box=box,minimum_full_path_support=.92)


def _body(gray,symbol,staff):
    box=symbol['box'];u=staff['sp']
    seed=dict(center=[(box[0]+box[2])/2,(box[1]+box[3])/2],size=[box[2]-box[0],box[3]-box[1]])
    ruler=dict(points=[dict(source_lines=[[float(x),staff['y0']+k*u]for k in range(5)])for x in [staff['x0'],staff['x1']]])
    classification=shapes(gray,seed,ruler,u)
    matches=[s for s in classification if s['kind']=='half'and s['accepted']]
    if len(matches)==1:
        shape=matches[0];head=dict(center=shape['center'],size=shape['size'])
    else:
        # Font-specific template mismatch is not solved by lowering its IoU
        # gate. Use independent enclosed-white topology at the native body:
        # actual unmodified source holes, a cross-checked line ruler, an
        # observed full physical stem, and the model's high-confidence half.
        if any(s['kind']=='filled'and s['accepted']for s in classification):return None
        xa,ya,xb,yb=[round(box[0]-.3*u),round(box[1]-.3*u),round(box[2]+.3*u),round(box[3]+.3*u)]
        if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
        white=(gray[ya:yb,xa:xb]>=140).astype('uint8')
        _,_,stats,centers=cv2.connectedComponentsWithStats(white);holes=[]
        for bb,center in zip(stats[1:],centers[1:]):
            x,y,w,h,area=map(int,bb);cx,cy=center+[xa,ya]
            if x==0 or y==0 or x+w==white.shape[1]or y+h==white.shape[0]:continue
            if not .04*u*u<area<.8*u*u or not .4*u<w<1.4*u or not .15*u<h<1.1*u:continue
            if abs(cx-seed['center'][0])>.4*u or abs(cy-seed['center'][1])>.4*u:continue
            holes.append(dict(box=[xa+x,ya+y,w,h],area=area,center=[float(cx),float(cy)]))
        if not holes:return None
        shape=dict(kind='half',center=seed['center'],size=seed['size'],
                   basis='enclosed_source_white_cavity_and_physical_stem',holes=holes,
                   actual_line_proofs=classification[0]['actual_line_proofs']if classification else None,
                   pitch_not_reestimated=True,
                   generic_template_gate_unchanged=True)
        head=seed
    stems=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
    if len(stems)!=1:return None
    return dict(shape=shape,stem=stems[0])


def plan(case,gray=None):
    case=Path(case);layout=load(case/'layout.json');tokens=load(case/'source.reading.json')['tokens']
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    grouped=collections.defaultdict(list)
    for s in layout['syms']:
        r=tokens.get(str(s['i']),{})
        if s['staff']<0 or r.get('real',{}).get('p',0)<.95 or r.get('cls',{}).get('p',0)<.9:continue
        if r.get('cls',{}).get('v')!='note_half' or r.get('dots',{}).get('v')!=0 or r.get('grace',{}).get('v')!='none' or r.get('tup',{}).get('v')!='none' or r.get('chord',1)>.1:continue
        if r.get('onset_p',0)<.65:continue
        grouped[s['staff'],s['bar'],r['voice']['v']].append(s)
    proposals=[]
    for (staff_id,bar,voice),notes in grouped.items():
        staff=layout['staves'][staff_id];u=staff['sp'];notes.sort(key=lambda n:n['box'][0])
        for a,b in zip(notes,notes[1:]):
            ra,rb=[tokens[str(s['i'])]for s in [a,b]]
            if abs(float(rb['onset'])-float(ra['onset'])-1)>.025:continue
            ax=(a['box'][0]+a['box'][2])/2;bx=(b['box'][0]+b['box'][2])/2
            if not 4*u<bx-ax<24*u:continue
            beams=[]
            for beam in layout['syms']:
                rr=tokens.get(str(beam['i']),{})
                if beam['staff']!=staff_id or beam['bar']!=bar or rr.get('cls',{}).get('v')!='beam' or rr.get('real',{}).get('p',0)<.95:continue
                if not ax+.7*u<beam['box'][0]<beam['box'][2]<bx-.7*u:continue
                proof=floating_strokes(gray,beam['box'],u)
                if proof is not None:beams.append((beam,proof))
            if len(beams)!=1:continue
            beam,proof=beams[0];bodies=[_body(gray,s,staff)for s in [a,b]]
            if any(b is None for b in bodies):continue
            if bodies[0]['stem']['direction']!=bodies[1]['stem']['direction']:continue
            # Floating strokes stay on the stem side of both positive hollow
            # bodies and between their physical stems, without touching them.
            up=bodies[0]['stem']['direction']=='up'
            if any((beam['box'][3]>q['shape']['center'][1]-.8*u)if up else(beam['box'][1]<q['shape']['center'][1]+.8*u)for q in bodies):continue
            if not(bodies[0]['stem']['x']+.5*u<beam['box'][0]and beam['box'][2]<bodies[1]['stem']['x']-.5*u):continue
            proposals.append(dict(source_symbols=[a['i'],b['i']],source_staff=staff_id,source_bar=bar,source_voice=voice,
                                  expected_raw_onsets=[ra['onset'],rb['onset']],strokes=proof['count'],beam_symbol=beam['i'],
                                  actual_floating_strokes=proof,positive_hollow_bodies=bodies,
                                  nominal_duration='2',performance_duration_each='1',reference_used=False))
    return proposals


def repair(root,owners,proposals):
    result=copy.deepcopy(root);changes=[];allnotes=result.findall('.//note')
    if len(allnotes)!=len(owners):raise ValueError('Current source note identities do not match')
    for p in proposals:
        chosen=[]
        for symbol in p['source_symbols']:
            matches=[(i,n,o)for i,(n,o)in enumerate(zip(allnotes,owners))if o.get('proof')and o['proof']['symbol_index']==symbol and o['proof'].get('source_staff_index')==p['source_staff']]
            if len(matches)!=1:break
            chosen.append(matches[0])
        if len(chosen)!=2:continue
        (ia,a,oa),(ib,b,ob)=chosen
        if(oa['part'],oa['measure'],oa['staff'],oa['voice'])!=(ob['part'],ob['measure'],ob['staff'],ob['voice']):continue
        part=result.findall('part')[oa['part']-1];measure=part.findall('measure')[oa['measure']-1]
        div=1
        for m in part.findall('measure')[:oa['measure']]:
            if m.findtext('attributes/divisions'):div=int(m.findtext('attributes/divisions'))
        if any(n.findtext('type')not in ['half','quarter']or n.find('chord')is not None or n.find('dot')is not None or n.find('time-modification')is not None or n.find('notations/ornaments/tremolo')is not None or F(n.findtext('duration'))not in [div,2*div] for n in [a,b]):continue
        siblings=list(measure);apos=siblings.index(a);bpos=siblings.index(b)
        if any(n.tag=='note'for n in siblings[apos+1:bpos]):continue
        # The old writer may encode the source onsets as a backup either
        # between the two half notes or after them. Remove only negative gaps
        # internal to this voice, never the backup that changes staffs/voices.
        gaps=[n for n in siblings[apos+1:bpos]if n.tag=='backup']
        if any(n.tag=='forward'for n in siblings[apos+1:bpos]):continue
        following=next((n for n in siblings[bpos+1:]if n.tag=='note'),None)
        same_next=following is not None and following.findtext('voice','1')==a.findtext('voice','1')and following.findtext('staff','1')==a.findtext('staff','1')
        if same_next:
            end=siblings.index(following)
            if any(n.tag=='forward'for n in siblings[bpos+1:end]):continue
            gaps.extend(n for n in siblings[bpos+1:end]if n.tag=='backup')
        excess=F(a.findtext('duration'))+F(b.findtext('duration'))-2*div
        if excess<=0 or sum((F(n.findtext('duration'))for n in gaps),F(0))!=excess:continue
        before=[E.tostring(n,encoding='unicode')for n in [a,b]+gaps]
        for n,kind in [(a,'start'),(b,'stop')]:
            n.find('duration').text=str(div)
            n.find('type').text='half'
            tm=E.Element('time-modification');E.SubElement(tm,'actual-notes').text='2';E.SubElement(tm,'normal-notes').text='1';E.SubElement(tm,'normal-type').text='half'
            insert=next((i for i,e in enumerate(n)if e.tag in ['stem','notehead','notehead-text','staff','beam','notations','lyric']),len(n));n.insert(insert,tm)
            notations=n.find('notations')
            if notations is None:notations=E.SubElement(n,'notations')
            ornaments=notations.find('ornaments')
            if ornaments is None:ornaments=E.SubElement(notations,'ornaments')
            E.SubElement(ornaments,'tremolo',type=kind).text=str(p['strokes'])
        for gap in gaps:measure.remove(gap)
        changes.append(dict(part=oa['part'],measure=oa['measure'],staff=oa['staff'],voice=oa['voice'],note_ordinals=[ia,ib],source_proof=p,before=before,after=[E.tostring(n,encoding='unicode')for n in [a,b]],removed_backup_quarters=str(excess/div),reference_used=False))
    return result,changes
