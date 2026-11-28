"""Reread actual font-height baselines at two crop margins, retaining source maps.

The two recognitions share model/source and are correlated. Glyph identity,
font positions and competing views remain explicit; no reference text is used.
"""
import copy
import json
import sys
from pathlib import Path
import numpy as np
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75')]
from source_lyric_spacing import recognize_row,engine
from source_positions import refine_row
from source_glyph_groups import glyph_groups
from source_literal_one_v2 import annotate
from source_lyric_characters import characters

def refine(gray,row,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    ref=[c['source_glyph_proof']for s in row['segments']for c in s['characters']
        if c.get('source_glyph_proof')and c['confidence']>=.85 and c['text']!='一'
        and .65*(row['bottom']-row['top'])<=c['source_glyph_proof']['height']<=1.2*(row['bottom']-row['top'])
        and .5<=c['source_glyph_proof']['width']/c['source_glyph_proof']['height']<=1.5]
    if len(ref)<3:return copy.deepcopy(row)
    top=round(np.median([g['box'][1]for g in ref]));bottom=round(np.median([g['box'][3]for g in ref]));h=bottom-top
    if h<=0:return copy.deepcopy(row)
    # The same full font band in actual source; margins only affect OCR view.
    source=Path(row['spacing_view']['source']);views=[]
    for i,margin in enumerate([.08,.2]):
        current=copy.deepcopy(row);current.update(top=top,bottom=bottom)
        xa,_,xb,_=row['box'];xa=max(0,round(xa-3*row['unit']))
        current['box']=[xa,max(0,top-round(margin*h)),xb,min(gray.shape[0],bottom+round(margin*h))]
        recognized=recognize_row(source,current,output/f'view-{i}')
        views.append(refine_row(recognized,gray))
    first,second=views
    def bybox(view):
        index={}
        for s in view['segments']:
            for c in s['characters']:
                if c.get('source_glyph_proof'):index.setdefault(tuple(c['source_glyph_proof']['box']),[]).append(c)
        return {k:v[0]for k,v in index.items()if len(v)==1}
    a,b=bybox(first),bybox(second);prior=bybox(row);new=[];reviews=[]
    for key,char in a.items():
        other=b.get(key)
        if not other or char['text']!=other['text']:continue
        isolated=None
        if min(char['confidence'],other['confidence'])<.9:
            if char['text']!='一'or min(char['confidence'],other['confidence'])<.4 or max(char['confidence'],other['confidence'])<.9:continue
            g=char['source_glyph_proof'];x0,y0,x1,y1=g['box'];margin=round(.3*h)
            view=cv2.copyMakeBorder(gray[top:bottom,x0:x1],margin,margin,margin,margin,cv2.BORDER_CONSTANT,value=255)
            answer=engine()(view,use_det=False,use_cls=False,use_rec=True)
            isolated={'texts':list(answer.txts or []),'scores':list(map(float,answer.scores)),
                'actual_source_box':[x0,top,x1,bottom],'white_padding_pixels':margin,'same_model_and_source_correlated':True}
            if isolated['texts']!=['一']or isolated['scores'][0]<.9:continue
            out=output/f'isolated-one-{len(new):03}.png';cv2.imwrite(str(out),view);isolated['view_path']=str(out.resolve())
        if key in prior and prior[key]['text']!=char['text']:
            reviews.append({'old_text':prior[key]['text'],'new_text':char['text'],'source_box':key,'reason':'cross_view_identity_conflict_not_overwritten'});continue
        c=copy.deepcopy(char);c['confidence']=min(max(char['confidence'],other['confidence']),isolated['scores'][0])if isolated else min(char['confidence'],other['confidence'])
        c['source_tight_band_support']={'same_text_in_two_source_crop_margins':True,'first_score':char['confidence'],
            'second_score':other['confidence'],'same_model_and_source_correlated':True,'font_top':top,'font_bottom':bottom,
            'source_pixels_not_modified':True,'not_a_calibrated_probability':True,'isolated_source_glyph_reading':isolated}
        new.append(c)
    combined=copy.deepcopy(row);tokens=[c for s in combined['segments']for c in s['characters']]
    for c in new:
        g=c['source_glyph_proof'];same=[v for v in tokens if v.get('source_glyph_proof')and abs(v['source_glyph_proof']['x']-g['x'])<.3*row['unit']]
        if same and any(v['text']!=c['text']for v in same):continue
        if same:
            for old in same:tokens.remove(old)
        tokens.append(c)
    # Preserve role punctuation in original order; use physical glyph/box x for
    # new hypotheses, which the final owning lyric assignment checks again.
    tokens.sort(key=lambda c:c.get('source_glyph_proof',{}).get('x',float(np.asarray(c['box'])[:,0].mean())))
    combined.update(top=top,bottom=bottom,box=first['box'],segments=[{'text':''.join(c['text']for c in tokens),
        'characters':tokens,'confidence':None,'box':first['segments'][0]['box']}],text=''.join(c['text']for c in tokens))
    combined['tight_band_review']=reviews
    combined['tight_band_views']=[{'box':v['box'],'spacing_view':v['spacing_view'],'text':v['text']}for v in views]
    combined['tight_band_support_count']=len(new)
    supporting=copy.deepcopy(second)
    if any(c.get('source_tight_band_support',{}).get('isolated_source_glyph_reading')for c in new):
        for segment in supporting['segments']:
            for c in segment['characters']:
                matches=[v for v in new if v['text']==c['text']and v['box']==c['box']and v['source_tight_band_support'].get('isolated_source_glyph_reading')]
                if len(matches)==1:
                    c['original_row_margin_score']=c['confidence']
                    c['confidence']=matches[0]['source_tight_band_support']['isolated_source_glyph_reading']['scores'][0]
                    c['local_source_glyph_reading']=matches[0]['source_tight_band_support']['isolated_source_glyph_reading']
    return annotate([combined],gray,[supporting])[0]
