"""Support an unchanged low-score hypothesis with two source-bound OCR views.

The selected score is the lower score of the two corroborating source decoders;
it is not a calibrated probability. No character identity or source box changes.
"""
import copy
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round75'))
from source_spacing_positions import glyph_groups

def overlap(box,glyph):
    q=np.asarray(box,float);x0,y0=q.min(axis=0);x1,y1=q.max(axis=0)
    a,b,c,d=glyph['box']
    return max(0,min(x1,c)-max(x0,a))*max(0,min(y1,d)-max(y0,b))/max(1,(c-a)*(d-b))

def source_observation(row,groups,target,source_rows):
    h=row['bottom']-row['top'];found=[]
    for other in source_rows:
        if other['staff_index']!=row['staff_index']:continue
        vertical=min(other['bottom'],row['bottom'])-max(other['top'],row['top'])
        if vertical<.5*min(other['bottom']-other['top'],h):continue
        for segment in other['segments']:
            for char in segment['characters']:
                if not(len(char['text'])==1 and '\u4e00'<=char['text']<='\u9fff')or char['confidence']<.85:continue
                center=float(np.asarray(char['box'])[:,0].mean())
                candidates=sorted((abs(g['x']-center)/h,i)for i,g in enumerate(groups)
                    if overlap(char['box'],g)>=.6)
                if not candidates or candidates[0][0]>.65:continue
                if len(candidates)>1 and candidates[1][0]-candidates[0][0]<.20:continue
                if candidates[0][1]==target:
                    found.append({'text':char['text'],'score':char['confidence'],'box':char['box'],
                        'source_row_id':other['row_id'],'baseline_overlap_pixels':vertical,
                        'glyph_covered_fraction':overlap(char['box'],groups[target])})
    # Multiple source hypotheses at one original glyph are not a unique vote.
    return found[0]if len(found)==1 else None

def fuse_row(row,gray,original_v4_rows,original_v5_rows):
    result=copy.deepcopy(row);groups=glyph_groups(gray,row);review=[];accepted=[]
    for segment in result['segments']:
        for char in segment['characters']:
            if char['confidence']>=.85 or not char.get('source_glyph_proof'):continue
            proof=char['source_glyph_proof']
            matching=[i for i,g in enumerate(groups)if all(g[k]==proof[k]for k in ['box','ink_pixels','height','width'])]
            if len(matching)!=1:
                review.append({'text':char['text'],'box':char['box'],'reason':'original_glyph_not_reproduced'})
                continue
            target=matching[0]
            a=source_observation(row,groups,target,original_v4_rows)
            b=source_observation(row,groups,target,original_v5_rows)
            if not a or not b or a['text']!=char['text']or b['text']!=char['text']:
                review.append({'text':char['text'],'box':char['box'],'reason':'two_unique_matching_source_views_not_confirmed',
                    'original_v4':a,'original_v5':b})
                continue
            before=char['confidence']
            support={'packed_score':before,'original_v4':a,'original_v5':b,
                'selected_score':min(a['score'],b['score']),
                'score_selection':'minimum_of_two_unique_matching_original_source_decoder_scores',
                'not_a_calibrated_probability':True,'text_identity_and_source_box_unchanged':True,
                'full_character_accuracy_verified':False}
            char['confidence']=support['selected_score']
            char['source_ocr_corroboration']=support
            accepted.append({'text':char['text'],'box':char['box'],'support':support})
    result['source_ocr_corroborations']=accepted
    result['source_ocr_corroboration_reviews']=review
    return result
