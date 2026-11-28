"""Original-pixel opening/carry evidence using independent five-line geometry."""
import math
from pathlib import Path
import sys
import numpy as np

from clef_state import cx,clef_code,bars,candidate_staves
from complete_clef_reader import read_complete
from octave_lines import staff_lines

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round103'))
from missing_heads import ink_support,center


def geometry_staff(staff,x,geometry):
    matches=[]
    for i,row in enumerate(geometry['staffs']):
        lines=staff_lines(row,x);sp=float(np.mean(np.diff(lines)))
        if .9<=sp/staff['sp']<=1.1 and abs(np.mean(lines)-(staff['y0']+staff['y1'])/2)<.35*sp:
            matches.append((i,row))
    return matches[0]if len(matches)==1 else None


def read_symbol(gray,layout,symbol,geometry):
    x,y=center(symbol);mapped=geometry_staff(layout['staves'][symbol['staff']],x,geometry)
    if mapped is None:return dict(accepted=False,reason='nonunique_independent_staff')
    gi,staff=mapped;proof=read_complete(gray,staff,(x,y));proof.update(symbol_id=symbol['i'],geometry_staff=gi)
    if proof.get('accepted'):
        sign,line,octave=proof['sign'],proof['line'],proof['octave_change']
        suffix={0:'',-1:'_8b',1:'_8a',-2:'_15b',2:'_15a'}.get(octave)
        proof['clef']=f'{sign}{line}'+suffix if suffix is not None else None
        a,b,w,h=proof['box'];sp=layout['staves'][symbol['staff']]['sp']
        if abs(a+w/2-x)>.7*sp:proof.update(accepted=False,reason='complete_glyph_belongs_to_another_location')
    return proof


def clear_prefix(gray,layout,tokens,staff_index,measure,first,geometry):
    staff=layout['staves'][staff_index];sp=staff['sp'];mapped=geometry_staff(staff,cx(first),geometry)
    if mapped is None or not first['cls'].startswith('note_'):
        return dict(clear=False,reason='first_note_or_independent_staff_unconfirmed')
    x,y=center(first)
    heads=[h for h in geometry['heads']if math.dist(h['center'],(x,y))<.25*sp]
    support_kind='single_independent_head'
    if not heads:
        members=[s for s in layout['syms']if s['staff']==staff_index and s['bar']==first['bar']
                 and s['cls'].startswith('note_')and abs(cx(s)-x)<.25*sp
                 and tokens.get(str(s['i']),{}).get('real',{}).get('p',0)>=.99]
        # HOMR sometimes detects one vertical chord-head region. It confirms
        # an attack boundary, not either member's pitch or musical duration.
        if len(members)>1 and all(ink_support(gray,s['box'])>=.8 for s in members):
            heads=[h for h in geometry['heads']if 'size'in h and abs(h['center'][0]-x)<.25*sp
                   and all(abs(center(s)[1]-h['center'][1])<=h['size'][1]/2+.15*sp for s in members)]
            support_kind='unique_independent_chord_head_region'
    if len(heads)!=1 or ink_support(gray,first['box'])<.8:
        return dict(clear=False,reason='first_note_pixels_or_geometry_unconfirmed')
    gi,row=mapped;left=layout['syms'][measure]['box'][0]+.45*sp;right=first['box'][0]-.55*sp
    lines=staff_lines(row,x);top=max(0,math.floor(lines[0]-3*sp));bottom=min(gray.shape[0],math.ceil(lines[-1]+3*sp))
    a=max(0,math.ceil(left));b=min(gray.shape[1],math.floor(right)+1)
    if b<=a:return dict(clear=False,reason='prefix_window_too_small_to_evaluate')
    ink=(gray[top:bottom,a:b]<140).copy()
    for col in range(a,b):
        for sy in staff_lines(row,col):
            lo=max(0,round(sy-.12*sp)-top);hi=min(ink.shape[0],round(sy+.12*sp)+1-top)
            if hi>lo:ink[lo:hi,col-a]=False
    masked=[]
    # Only a compact, confident accidental attached to this first attack may
    # occupy the prefix. It is too small to conceal a complete staff clef.
    for symbol in layout['syms']:
        token=tokens.get(str(symbol['i']),{});x0,y0,x1,y1=symbol['box']
        if symbol['staff']!=staff_index or symbol['bar']!=first['bar'] or not symbol['cls'].startswith('accid_'):continue
        if token.get('real',{}).get('p',0)<.99 or token.get('cls',{}).get('p',0)<.99:continue
        if x1-x0>sp or y1-y0>2.75*sp or not first['box'][0]-2*sp<x0<first['box'][0]:continue
        xa,xb=max(a,math.floor(x0)-1),min(b,math.ceil(x1)+2)
        ya,yb=max(top,math.floor(y0)-1),min(bottom,math.ceil(y1)+2)
        if xa<xb and ya<yb:ink[ya-top:yb-top,xa-a:xb-a]=False;masked.append(symbol['i'])
    remaining=int(np.count_nonzero(ink));limit=.15*sp*sp
    return dict(clear=remaining<limit,box=[a,top,b,bottom],remaining_nonstaff_ink=remaining,
                limit=limit,masked_compact_first_accidentals=masked,first_note=first['i'],geometry_staff=gi,
                first_attack_support=support_kind)


def collect(gray,layout,tokens,geometry):
    proofs={};prefix={};candidates=candidate_staves(layout,tokens)
    for si in candidates:
        for symbol in layout['syms']:
            if symbol['staff']==si and symbol['cls'].startswith('clef_'):
                proofs[str(symbol['i'])]=read_symbol(gray,layout,symbol,geometry)
        for measure,first,opening,internal in bars(layout,tokens,si):
            if first is not None and not opening and internal:
                prefix[str(measure)]=clear_prefix(gray,layout,tokens,si,measure,first,geometry)
    return proofs,prefix,dict(candidate_staves=candidates,clefs_read=len(proofs))
