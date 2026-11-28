"""Require source text agreement and正文 typography for a literal Chinese 一."""
import copy
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round76'))
from source_glyph_groups import glyph_groups
from source_lyric_corroboration import source_observation

def classify(row,char,gray,other_model_rows):
    if char['text']!='一'or char['confidence']<.9:return None
    proof=char.get('source_glyph_proof')
    if not proof:return None
    groups=glyph_groups(gray,row)
    indices=[i for i,g in enumerate(groups)if all(g[k]==proof[k]for k in ['box','ink_pixels','height','width'])]
    if len(indices)!=1:return None
    index=indices[0];g=groups[index]
    if g['height']/g['width']>=.25:return None
    references=[]
    for segment in row['segments']:
        for c in segment['characters']:
            p=c.get('source_glyph_proof')
            if not p or c['confidence']<.85 or c['text']=='一':continue
            if p['height']/p['width']<.5:continue
            if not any(all(q[k]==p[k]for k in ['box','ink_pixels','height','width'])for q in groups):continue
            references.append(p)
    references=sorted(references,key=lambda p:abs(p['x']-g['x']))[:4]
    if len(references)<2:return None
    font_height=float(np.median([p['height']for p in references]))
    font_top=float(np.median([p['box'][1]for p in references]))
    if max(p['height']for p in references)-min(p['height']for p in references)>.25*font_height:return None
    width_em=g['width']/font_height
    center_fraction=((g['box'][1]+g['box'][3])/2-font_top)/font_height
    if not(.6<=width_em<=1.15 and .25<=center_fraction<=.65 and g['height']<=.2*font_height):return None
    vote=source_observation(row,groups,index,other_model_rows)
    if not vote or vote['text']!='一'or vote['score']<.9:return None
    return {'packed_decoder_text':'一','packed_decoder_score':char['confidence'],'original_other_decoder':vote,
        'font_source_glyphs':[p['box']for p in references],'font_height_pixels':font_height,
        'stroke_width_em':width_em,'stroke_vertical_center_fraction':center_fraction,
        'original_glyph':g,'not_an_unconditional_horizontal_stroke_conversion':True,
        'full_semantic_and_lyric_accuracy_verified':False}

def annotate(rows,gray,other_model_rows):
    result=copy.deepcopy(rows)
    for row in result:
        decisions=[]
        for segment in row['segments']:
            for char in segment['characters']:
                decision=classify(row,char,gray,other_model_rows)
                if decision:
                    char['source_horizontal_text_support']=decision
                    decisions.append({'text':char['text'],'box':char['box'],'support':decision})
        row['source_literal_one_support']=decisions
    return result
