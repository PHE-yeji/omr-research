"""Tie compacted OCR hypotheses to actual original baseline ink groups.

Midpoints of inverse-mapped bbox endpoints are incorrect across removed space.
Read the midpoint before inverse mapping, then require nearby unique source ink.
"""
import copy
import numpy as np

def glyph_groups(gray,row):
    xa,ya,xb,yb=row['box']
    top,bottom=row['top'],row['bottom']
    ink=gray[top:bottom,xa:xb]<150
    support=np.any(ink,axis=0)
    starts=np.flatnonzero(support & ~np.r_[False,support[:-1]])
    ends=np.flatnonzero(support & ~np.r_[support[1:],False])+1
    h=bottom-top
    groups=[]
    for a,b in zip(starts,ends):
        if groups and a-groups[-1][1]<=max(2,round(.18*h)):
            groups[-1][1]=int(b)
        else:
            groups.append([int(a),int(b)])
    result=[]
    for a,b in groups:
        yy,xx=np.nonzero(ink[:,a:b])
        if not len(yy):continue
        width=b-a;height=int(yy.max()-yy.min()+1)
        if not .15*h<=width<=1.6*h:continue
        # Exclude vertical barline/stem fragments, retain real short horizontal 一.
        if height>3*width:continue
        result.append({'x':(a+b)/2+xa,'box':[a+xa,int(yy.min())+top,b+xa,int(yy.max())+top+1],
            'ink_pixels':len(yy),'height':height,'width':width})
    return result

def refine_row(row,gray):
    result=copy.deepcopy(row)
    columns=np.load(row['spacing_view']['pixel_map'])
    xa=row['box'][0];h=row['bottom']-row['top']
    groups=glyph_groups(gray,row)
    pending=[];unanchored=[]
    for si,segment in enumerate(row['segments']):
        result['segments'][si]['characters']=[]
        for char in segment['characters']:
            c=copy.deepcopy(char);q=np.asarray(c['box'],float)
            packed_x=np.interp(q[:,0]-xa,columns,np.arange(len(columns))).mean()
            center=float(np.interp(packed_x,np.arange(len(columns)),columns)+xa)
            ranked=sorted((abs(g['x']-center)/h,i)for i,g in enumerate(groups))
            if not ranked or ranked[0][0]>.65 or len(ranked)>1 and ranked[1][0]-ranked[0][0]<.20:
                if len(c['text'])==1 and '\u4e00'<=c['text']<='\u9fff':
                    unanchored.append({**c,'reason':'no_unique_nearby_original_glyph','inverse_mapped_ctc_center':center})
                    continue
                result['segments'][si]['characters'].append(c)
                continue
            pending.append((si,c,ranked[0][1],center))
    counts={}
    for _,_,gi,_ in pending:counts[gi]=counts.get(gi,0)+1
    for si,c,gi,center in pending:
        if counts[gi]!=1:
            unanchored.append({**c,'reason':'multiple_recognized_characters_claim_one_source_glyph'})
            continue
        g=groups[gi];x0,y0,x1,y1=g['box']
        c['ctc_estimate_before_ink_binding']=c['box']
        c['box']=[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
        c['source_position_basis']='unique_original_baseline_ink_group_near_inverse_mapped_compacted_ctc_center'
        c['source_glyph_proof']={**g,'inverse_mapped_ctc_center':center,
            'unique_recognized_character_owner':True,'glyph_text_independently_verified':False}
        result['segments'][si]['characters'].append(c)
    for segment in result['segments']:
        segment['characters'].sort(key=lambda c:np.asarray(c['box'])[:,0].mean())
    result['spacing_unanchored_characters']=unanchored
    result['source_glyph_groups']=groups
    return result
