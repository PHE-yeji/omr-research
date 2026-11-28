"""Classify an unread original glyph from a same-page source-labeled exemplar.

This adds provisional shape hypotheses, not calibrated OCR probabilities.
No expected text, reference score, work name, or note count is an input.
"""
import copy
import hashlib
import sys
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round75'))
from source_spacing_positions import glyph_groups
from source_lyric_corroboration import overlap

def complete(g,row):
    h=row['bottom']-row['top']
    return .75<=g['height']/h<=1.15 and .6<=g['width']/g['height']<=1.5

def normalized(gray,g):
    x0,y0,x1,y1=g['box'];a=(gray[y0:y1,x0:x1]<150).astype('uint8')
    h,w=a.shape;scale=min(36/h,60/w)
    image=cv2.resize(a,(round(w*scale),round(h*scale)),interpolation=cv2.INTER_NEAREST)
    result=np.zeros((64,64),np.uint8)
    y=(64-image.shape[0])//2;x=(64-image.shape[1])//2
    result[y:y+image.shape[0],x:x+image.shape[1]]=image
    return result

def weak_source_observation(row,groups,index,source_rows):
    h=row['bottom']-row['top'];observations=[]
    for other in source_rows:
        if other['staff_index']!=row['staff_index']:continue
        if min(other['bottom'],row['bottom'])-max(other['top'],row['top'])<.5*min(h,other['bottom']-other['top']):continue
        for segment in other['segments']:
            for char in segment['characters']:
                if char['confidence']<.5 or not(len(char['text'])==1 and '\u4e00'<=char['text']<='\u9fff'):continue
                center=np.asarray(char['box'])[:,0].mean()
                candidates=sorted((abs(g['x']-center)/h,i)for i,g in enumerate(groups)if overlap(char['box'],g)>=.6)
                if not candidates or candidates[0][0]>.65:continue
                if len(candidates)>1 and candidates[1][0]-candidates[0][0]<.20:continue
                if candidates[0][1]==index:
                    observations.append({'text':char['text'],'score':char['confidence'],'box':char['box'],'row_id':other['row_id']})
    return observations[0]if len(observations)==1 else None

def pair_score(a,ga,b,gb):
    aspect_a=ga['width']/ga['height'];aspect_b=gb['width']/gb['height']
    if abs(aspect_a/aspect_b-1)>.12:return None
    density_a=ga['ink_pixels']/(ga['height']**2)
    density_b=gb['ink_pixels']/(gb['height']**2)
    if not .75<=density_a/density_b<=1.33:return None
    best=None;aligned=None
    for dy in [-1,0,1]:
        for dx in [-1,0,1]:
            shifted=np.roll(np.roll(b,dy,axis=0),dx,axis=1)
            score=float(np.sum(a&shifted)/max(1,np.sum(a|shifted)))
            if best is None or score>best:
                best=score;aligned=shifted
    if best<.55:return None
    da=cv2.distanceTransform(1-aligned,cv2.DIST_L2,5)[a>0]
    db=cv2.distanceTransform(1-a,cv2.DIST_L2,5)[aligned>0]
    mean=float((da.mean()+db.mean())/2)
    p95=float(max(np.quantile(da,.95),np.quantile(db,.95)))
    if mean>.4 or p95>1.5:return None
    return {'normalized_iou':best,'symmetric_mean_distance_pixels':mean,
        'symmetric_p95_distance_pixels':p95,'normalization_height':36,'same_page_exemplar':True,
        'not_a_calibrated_character_probability':True}

def plan(gray,rows,other_model_rows):
    groups={r['row_id']:glyph_groups(gray,r)for r in rows}
    templates=[];owned={}
    for row in rows:
        rid=row['row_id'];gg=groups[rid];owned[rid]=set()
        for segment in row['segments']:
            for char in segment['characters']:
                proof=char.get('source_glyph_proof')
                if proof is None:continue
                indices=[i for i,g in enumerate(gg)if all(g[k]==proof[k]for k in ['box','ink_pixels','width','height'])]
                if len(indices)!=1:continue
                i=indices[0];owned[rid].add(i)
                if char['confidence']<.95 or not complete(gg[i],row):continue
                vote=weak_source_observation(row,gg,i,other_model_rows)
                if not vote or vote['text']!=char['text']:continue
                templates.append({'text':char['text'],'score':char['confidence'],'row_id':rid,'glyph':gg[i],
                    'other_model':vote,'mask':normalized(gray,gg[i])})
    proposals=[];reviews=[]
    for row in rows:
        rid=row['row_id']
        for i,g in enumerate(groups[rid]):
            if i in owned[rid]or not complete(g,row):continue
            target=normalized(gray,g);best_by_text={}
            # Keep best raw similarity of competing labels as a separate veto,
            # including labels that fail the stricter positive stroke checks.
            competitors={}
            for template in templates:
                a=g['width']/g['height'];b=template['glyph']['width']/template['glyph']['height']
                if abs(a/b-1)>.12:continue
                raw=float(np.sum(target&template['mask'])/max(1,np.sum(target|template['mask'])))
                competitors[template['text']]=max(competitors.get(template['text'],0),raw)
                score=pair_score(target,g,template['mask'],template['glyph'])
                if score is None:continue
                text=template['text']
                if text not in best_by_text or score['normalized_iou']>best_by_text[text]['score']['normalized_iou']:
                    best_by_text[text]={'template':template,'score':score}
            ranked=sorted(best_by_text.items(),key=lambda p:-p[1]['score']['normalized_iou'])
            if not ranked:continue
            text,winner=ranked[0]
            runner_up=max((v for k,v in competitors.items()if k!=text),default=0.)
            margin=winner['score']['normalized_iou']-runner_up
            if margin<.15:
                reviews.append({'row_id':rid,'glyph':g,'reason':'competing_source_character_shape','margin':margin});continue
            template={k:v for k,v in winner['template'].items()if k!='mask'}
            proposals.append({'row_id':rid,'text':text,'glyph':g,'template':template,'shape_score':winner['score'],
                'competing_class_margin':margin,'reference_used':False,'text_independently_verified':False})
    return {'proposals':proposals,'review':reviews,'source_pixel_array_sha256':hashlib.sha256(gray.tobytes()).hexdigest(),
        'template_count':len(templates),'reference_used':False,'full_lyric_accuracy_verified':False}

def apply(rows,proposal):
    result=copy.deepcopy(rows)
    for item in proposal['proposals']:
        row=next(r for r in result if r['row_id']==item['row_id'])
        x0,y0,x1,y1=item['glyph']['box']
        char={'text':item['text'],'confidence':0.0,'box':[[x0,y0],[x1,y0],[x1,y1],[x0,y1]],
            'source_position_basis':'unread_original_glyph_matched_to_same_page_source_exemplar',
            'source_glyph_proof':item['glyph'],'source_repeat_match':item}
        # Keep the raw decoder hypothesis elsewhere; place the new glyph before
        # punctuation overlapping it, preserving the actual source reading order.
        chars=[c for segment in row['segments']for c in segment['characters']]
        center=item['glyph']['x'];at=len(chars)
        for j,c in enumerate(chars):
            q=np.asarray(c['box']);cx=float(q[:,0].mean())
            if cx>center or not(len(c['text'])==1 and '\u4e00'<=c['text']<='\u9fff')and overlap(c['box'],item['glyph'])>=.5:
                at=j;break
        chars.insert(at,char)
        row['pre_repeat_segments']=copy.deepcopy(row['segments'])
        row['segments']=[{'text':''.join(c['text']for c in chars),'characters':chars,
            'confidence':None,'box':[[row['box'][0],row['box'][1]],[row['box'][2],row['box'][1]],
                                   [row['box'][2],row['box'][3]],[row['box'][0],row['box'][3]]]}]
        row['text']=''.join(c['text']for c in chars)
    return result
