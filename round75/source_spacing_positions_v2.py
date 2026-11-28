"""Keep punctuation in reading order without consuming CJK glyph ownership."""
import copy
import numpy as np
from source_spacing_positions import glyph_groups

def refine_row(row,gray):
    result=copy.deepcopy(row)
    columns=np.load(row['spacing_view']['pixel_map'])
    xa=row['box'][0];h=row['bottom']-row['top']
    groups=glyph_groups(gray,row)
    pending=[];unanchored=[]
    for si,segment in enumerate(row['segments']):
        result['segments'][si]['characters']=[]
        for ci,char in enumerate(segment['characters']):
            c=copy.deepcopy(char);q=np.asarray(c['box'],float)
            c['recognition_sequence_index']=ci
            # Punctuation may share a projection group with a Chinese glyph.
            # Its CTC hypothesis is retained, not promoted into a sung syllable.
            if not(len(c['text'])==1 and '\u4e00'<=c['text']<='\u9fff'):
                result['segments'][si]['characters'].append(c)
                continue
            packed_x=np.interp(q[:,0]-xa,columns,np.arange(len(columns))).mean()
            center=float(np.interp(packed_x,np.arange(len(columns)),columns)+xa)
            ranked=sorted((abs(g['x']-center)/h,i)for i,g in enumerate(groups))
            if not ranked or ranked[0][0]>.65 or len(ranked)>1 and ranked[1][0]-ranked[0][0]<.20:
                unanchored.append({**c,'reason':'no_unique_nearby_original_glyph','inverse_mapped_ctc_center':center})
                continue
            pending.append((si,c,ranked[0][1],center))
    counts={}
    for _,_,gi,_ in pending:counts[gi]=counts.get(gi,0)+1
    for si,c,gi,center in pending:
        if counts[gi]!=1:
            unanchored.append({**c,'reason':'multiple_recognized_cjk_characters_claim_one_source_group'})
            continue
        g=groups[gi];x0,y0,x1,y1=g['box']
        c['ctc_estimate_before_ink_binding']=c['box']
        c['box']=[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
        c['source_position_basis']='unique_original_baseline_ink_group_near_inverse_mapped_compacted_ctc_center'
        c['source_glyph_proof']={**g,'inverse_mapped_ctc_center':center,
            'unique_recognized_cjk_owner':True,'may_include_neighboring_punctuation_ink':True,
            'glyph_text_independently_verified':False}
        result['segments'][si]['characters'].append(c)
    for segment in result['segments']:
        segment['characters'].sort(key=lambda c:c['recognition_sequence_index'])
    result['spacing_unanchored_characters']=unanchored
    result['source_glyph_groups']=groups
    return result
