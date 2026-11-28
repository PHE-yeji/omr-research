"""Use complete whole-note bodies to recover displaced seconds in a chord."""
import copy
import collections
import functools
import json
import sys
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_crosschecked_staff_ruler import measured_lines
from source_extended_stem import stem

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))


def source_context(layout,tokens,staff_id,bar,x):
    """Actual local clef/key glyph readings for a newly restored member."""
    staff=layout['staves'][staff_id];head=tokens.get(str(staff['bars'][0]),{})
    clef=head.get('clef',{});key=head.get('key',{})
    if clef.get('p',0)<.98 or key.get('p',0)<.98 or clef.get('v')!='G2'or not isinstance(key.get('v'),int):return None
    name=key['v'];key_class='keySig_'+str(abs(name))+('f'if name<0 else's')if name else'keySig_0'
    found={}
    for kind,cls in [('clef','clef_G2'),('key',key_class)]:
        matches=[s for s in layout['syms']if s['staff']==staff_id and s['box'][2]<x and tokens.get(str(s['i']),{}).get('cls',{}).get('v')==cls
                 and tokens.get(str(s['i']),{}).get('cls',{}).get('p',0)>=.98 and tokens.get(str(s['i']),{}).get('real',{}).get('p',0)>=.95]
        if len(matches)!=1:return None
        found[kind]=dict(symbol=matches[0]['i'],box=matches[0]['box'],reading=tokens[str(matches[0]['i'])])
    if any(s['staff']==staff_id and s['bar']==bar and s['box'][0]<x and tokens.get(str(s['i']),{}).get('cls',{}).get('v','').startswith('accid_')for s in layout['syms']):return None
    return dict(clef='G2',key=name,source_glyphs=found,no_detected_accidental_before_attack_in_bar=True)


@functools.lru_cache(maxsize=32)
def _bank(u):
    bank=[]
    for name in ['Bravura.otf','Leland.otf']:
        for scale in [.9,1.,1.1,1.2]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
            for code,kind in [(0xe0a2,'whole'),(0xe0a3,'half'),(0xe0a4,'filled')]:
                image=Image.new('L',(120,120),255)
                ImageDraw.Draw(image).text((30,60),chr(code),font=font,fill=0,anchor='ls')
                ink=(np.asarray(image)<140).astype('float32');yy,xx=np.where(ink)
                bank.append(dict(kind=kind,font=name,scale=scale,ink=ink[yy.min():yy.max()+1,xx.min():xx.max()+1]))
    return bank


def whole_body(gray,symbol,staff):
    b=symbol['box'];u=staff['sp'];x,y=(b[0]+b[2])/2,(b[1]+b[3])/2
    head=dict(center=[x,y],size=[b[2]-b[0],b[3]-b[1]])
    ruler=dict(points=[dict(source_lines=[[float(xx),staff['y0']+i*u]for i in range(5)])for xx in [staff['x0'],staff['x1']]])
    lines=measured_lines(gray,head,ruler,u)
    if lines is None:return None
    # Whole heads have a measured, closed white cavity; source pixels are not
    # healed/filled to manufacture it. Staff-line masking is only for template
    # competition and comes from positive independent line measurements.
    xa,ya,xb,yb=round(b[0]-.3*u),round(b[1]-.3*u),round(b[2]+.3*u),round(b[3]+.3*u)
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]:return None
    white=(gray[ya:yb,xa:xb]>=140).astype('uint8')
    _,_,stats,centers=cv2.connectedComponentsWithStats(white);holes=[]
    for box,c in zip(stats[1:],centers[1:]):
        a,bx,w,h,area=map(int,box);cx,cy=c+[xa,ya]
        if not a or not bx or a+w==white.shape[1]or bx+h==white.shape[0]:continue
        if .05*u*u<area<1.2*u*u and abs(cx-x)<.45*u and abs(cy-y)<.45*u:
            holes.append(dict(box=[xa+a,ya+bx,w,h],area=area,center=[float(cx),float(cy)]))
    if not holes:return None
    if any(stem(gray,head,u,up)is not None for up in [True,False]):return None
    # Search a fixed physical font bank; both half and filled rivals compete.
    xa,ya=max(0,round(x-2*u)),max(0,round(y-1.6*u))
    xb,yb=min(gray.shape[1],round(x+2*u)+1),min(gray.shape[0],round(y+1.6*u)+1)
    actual=(gray[ya:yb,xa:xb]<140).astype('float32');mask=np.ones_like(actual)
    for yy in lines['lines']:
        lo,hi=max(0,round(yy-.11*u)-ya),min(mask.shape[0],round(yy+.11*u)+1-ya)
        if hi>lo:mask[lo:hi]=0
    observed=actual*mask;rows=[]
    for template in _bank(round(u,1)):
        glyph=template['ink'];hh,ww=glyph.shape
        if hh>actual.shape[0]or ww>actual.shape[1]:continue
        inter=cv2.matchTemplate(observed,glyph,cv2.TM_CCORR)
        expected=cv2.matchTemplate(mask,glyph,cv2.TM_CCORR)
        count=cv2.matchTemplate(observed,np.ones_like(glyph),cv2.TM_CCORR)
        scores=inter/np.maximum(1,expected+count-inter)
        ys,xs=np.indices(scores.shape);cx=xs+xa+ww//2;cy=ys+ya+hh//2
        valid=(abs(cx-x)<.3*u)&(abs(cy-y)<.3*u)
        eligible=np.where(valid,scores,-1)
        iy,ix=np.unravel_index(np.argmax(eligible),eligible.shape)
        rows.append(dict(kind=template['kind'],font=template['font'],scale=template['scale'],iou=float(scores[iy,ix]),
                         expected_coverage=float(inter[iy,ix]/max(1,expected[iy,ix])),observed_coverage=float(inter[iy,ix]/max(1,count[iy,ix])),
                         center=[int(cx[iy,ix]),int(cy[iy,ix])],size=[ww,hh]))
    best=max((r for r in rows if r['kind']=='whole'),key=lambda r:r['iou'])
    rival=max(r['iou']for r in rows if r['kind']!='whole')
    if not(best['iou']>.7 and best['iou']-rival>.12 and best['expected_coverage']>.8):return None
    return dict(whole_shape=best,rival_iou=rival,actual_white_cavities=holes,
                actual_line_proof=lines,no_observed_attached_stem=True,source_box=symbol['box'])


def plan(case,gray=None):
    case=Path(case);layout=load(case/'layout.json');tokens=load(case/'source.reading.json')['tokens']
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    groups=collections.defaultdict(list)
    for s in layout['syms']:
        r=tokens.get(str(s['i']),{})
        if s['staff']<0 or r.get('real',{}).get('p',0)<.95 or r.get('cls',{}).get('v')!='note_whole'or r.get('cls',{}).get('p',0)<.98:continue
        if r.get('dots',{}).get('v')!=0 or r.get('grace',{}).get('v')!='none'or r.get('tup',{}).get('v')!='none'or r.get('onset_p',0)<.95:continue
        groups[s['staff'],s['bar'],r['voice']['v'],round(r['onset'],6)].append(s)
    proposals=[]
    for (staff_id,bar,voice,onset),notes in groups.items():
        if len(notes)!=2:continue
        roots=[s for s in notes if tokens[str(s['i'])].get('chord',0)<=.5]
        members=[s for s in notes if tokens[str(s['i'])].get('chord',0)>.5]
        if len(roots)!=1 or len(members)!=1:continue
        root,member=roots[0],members[0];staff=layout['staves'][staff_id];u=staff['sp']
        a,b=root['box'],member['box'];ax,ay=(a[0]+a[2])/2,(a[1]+a[3])/2;bx,by=(b[0]+b[2])/2,(b[1]+b[3])/2
        pos_a=tokens[str(root['i'])]['pos'];pos_b=tokens[str(member['i'])]['pos']
        if min(pos_a.get('p',0),pos_b.get('p',0))<.98 or abs(pos_a['v']-pos_b['v'])!=1:continue
        if not 1.5*u<abs(ax-bx)<2.25*u or not .3*u<abs(ay-by)<.75*u:continue
        bodies=[whole_body(gray,s,staff)for s in [root,member]]
        if any(p is None for p in bodies):continue
        line_a=bodies[0]['actual_line_proof']['lines'][:5];line_b=bodies[1]['actual_line_proof']['lines'][:5]
        if max(abs(x-y)for x,y in zip(line_a,line_b))>.15*u:continue
        # Actual body displacement must agree with the raw diatonic second.
        spacing=float(np.median(np.diff(line_a)));mid=float(line_a[2])
        if any(abs((mid-y)/(spacing/2)-p['v'])>.25 for y,p in [(ay,pos_a),(by,pos_b)]):continue
        proposals.append(dict(root_symbol=root['i'],member_symbol=member['i'],source_staff=staff_id,source_bar=bar,voice=voice,raw_onset=onset,
                              type='whole',dots=0,source_positions=[pos_a,pos_b],source_bodies=bodies,
                              old_fixed_radius_spaces=1.5,actual_center_distance_spaces=abs(ax-bx)/u,
                              source_context=source_context(layout,tokens,staff_id,bar,min(ax,bx)),
                              member_classification=tokens[str(member['i'])]['chord'],reference_used=False))
    return proposals


def _restore_missing_member(result,notes,owners,p,native):
    if native is None or not p.get('source_context'):return None
    attachment=next((a for a in native['extended_attachments']if(a['member_symbol'],a['root_symbol'])==(p['member_symbol'],p['root_symbol'])),None)
    if attachment is None:return None
    def actual(symbol):
        return[n for n in native['native_notes']if n.get('source_proof')and n['source_proof']['symbol_index']==symbol and n['source_proof'].get('source_staff')==p['source_staff']]
    roots,members=actual(p['root_symbol']),actual(p['member_symbol'])
    if len(roots)!=1 or len(members)!=1:return None
    nr,nm=roots[0],members[0]
    if(nr['part'],nr['measure'],nr['staff'],nr['voice'])!=(nm['part'],nm['measure'],nm['staff'],nm['voice']):return None
    matched=[(i,n,o)for i,(n,o)in enumerate(zip(notes,owners))if o.get('proof')and o['proof']['symbol_index']==p['root_symbol']and o['proof'].get('source_staff_index')==p['source_staff']]
    if len(matched)!=1:return None
    if any(o.get('proof')and o['proof']['symbol_index']==p['member_symbol']and o['proof'].get('source_staff_index')==p['source_staff']for o in owners):return None
    ordinal,rootnode,owner=matched[0]
    if(owner['part'],owner['measure'],owner['staff'],owner['voice'])!=(nr['part'],nr['measure'],nr['staff'],nr['voice']):return None
    original_root=E.fromstring(nr['xml']);member=E.fromstring(nm['xml'])
    if rootnode.findtext('type')!='whole'or member.findtext('type')!='whole'or member.find('chord')is None:return None
    if E.tostring(rootnode.find('pitch'))!=E.tostring(original_root.find('pitch')):return None
    context=p['source_context'];position=p['source_positions'][1]['v'];index=34+position
    expected_step='CDEFGAB'[index%7];expected_octave=index//7
    # The measured staff ruler already confirms this exact diatonic position.
    if(member.findtext('pitch/step'),int(member.findtext('pitch/octave')))!=(expected_step,expected_octave):return None
    fifths=context['key'];flat='BEADGCF';sharp='FCGDAEB'
    alter=-1 if fifths<0 and expected_step in flat[:abs(fifths)]else 1 if fifths>0 and expected_step in sharp[:fifths]else 0
    if int(member.findtext('pitch/alter','0'))!=alter:return None
    # Scale divisions to the current target while preserving written type.
    member.find('duration').text=rootnode.findtext('duration')
    for lyric in member.findall('lyric'):member.remove(lyric)
    part=result.findall('part')[owner['part']-1];measure=part.findall('measure')[owner['measure']-1]
    if any(n.find('pitch')is not None and E.tostring(n.find('pitch'))==E.tostring(member.find('pitch'))for n in measure.findall('note')):return None
    measure.insert(list(measure).index(rootnode)+1,member)
    return dict(kind='restore_clipped_member',part=owner['part'],measure=owner['measure'],staff=owner['staff'],voice=owner['voice'],
                root_old_ordinal=ordinal,new_member_source_identity=nm['source_proof'],new_member_xml=E.tostring(member,encoding='unicode'),
                source_proof=p,native_writer_attachment=attachment,
                existing_notes_and_lyrics_exact=True,reference_used=False)


def repair(root,owners,proposals,native=None):
    result=copy.deepcopy(root);notes=result.findall('.//note');changes=[]
    if len(notes)!=len(owners):raise ValueError('Source ownership no longer matches candidate nodes')
    for p in proposals:
        chosen=[]
        for symbol in [p['root_symbol'],p['member_symbol']]:
            matches=[(i,n,o)for i,(n,o)in enumerate(zip(notes,owners))if o.get('proof')and o['proof']['symbol_index']==symbol and o['proof'].get('source_staff_index')==p['source_staff']]
            if len(matches)!=1:break
            chosen.append(matches[0])
        if len(chosen)!=2:
            restored=_restore_missing_member(result,notes,owners,p,native)
            if restored is not None:changes.append(restored)
            continue
        (ia,a,oa),(ib,b,ob)=chosen
        if(oa['part'],oa['measure'],oa['staff'],oa['voice'])!=(ob['part'],ob['measure'],ob['staff'],ob['voice']):continue
        if any(n.findtext('type')!='whole'or n.find('chord')is not None or n.find('grace')is not None or n.find('dot')is not None or n.find('time-modification')is not None for n in [a,b]):continue
        part=result.findall('part')[oa['part']-1];measure=part.findall('measure')[oa['measure']-1];children=list(measure)
        start,end=children.index(a),children.index(b)
        if start>=end or any(n.tag!='backup'for n in children[start+1:end]):continue
        gaps=[n for n in children[start+1:end]if n.tag=='backup']
        if len(gaps)!=1 or any(n.tag=='forward'for n in children[start+1:end]):continue
        if a.findtext('duration')!=b.findtext('duration')or gaps[0].findtext('duration')!=a.findtext('duration'):continue
        before=[E.tostring(n,encoding='unicode')for n in [a,gaps[0],b]]
        b.insert(0,E.Element('chord'));measure.remove(gaps[0])
        changes.append(dict(kind='existing_member_attachment',part=oa['part'],measure=oa['measure'],staff=oa['staff'],voice=oa['voice'],
                            note_ordinals=[ia,ib],source_proof=p,before=before,
                            after=[E.tostring(n,encoding='unicode')for n in [a,b]],
                            existing_pitches_durations_and_local_onsets_unchanged=True,reference_used=False))
    return result,changes
