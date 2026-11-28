"""Match recognizer views to actual original glyphs, without reference text."""
import copy
import json
import sys
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round76'),str(ROOT/'round75')]
from source_positions import refine_row
from source_glyph_groups import glyph_groups
from source_lyric_spacing import engine
from source_literal_one_v2 import annotate

def cjk(text):return len(text)==1 and '\u4e00'<=text<='\u9fff'

def position(char,row):
    if char.get('source_glyph_proof'):return char['source_glyph_proof']['x']
    columns=np.load(row['spacing_view']['pixel_map'])
    q=np.asarray(char['box']);a=np.interp(q[:,0]-row['box'][0],columns,np.arange(len(columns)))
    return float(np.interp(a.mean(),np.arange(len(columns)),columns)+row['box'][0])

def isolated(gray,g,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    x0,y0,x1,y1=g['box'];crop=gray[y0:y1,x0:x1];margin=round(.4*(y1-y0))
    view=cv2.copyMakeBorder(crop,margin,margin,margin,margin,cv2.BORDER_CONSTANT,value=255)
    cv2.imwrite(str(output/'source-glyph-with-white-padding.png'),view)
    answer=engine()(view,use_det=False,use_cls=False,use_rec=True)
    result={'texts':list(answer.txts or []),'scores':[float(v)for v in answer.scores],
        'source_box':g['box'],'padding_em':.4,'source_pixels_not_modified':True,
        'not_a_calibrated_character_probability':True}
    (output/'reading.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result

def fuse_row(base,mobile_raw,server_raw,gray,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    mobile=refine_row(mobile_raw,gray);server=refine_row(server_raw,gray)
    gg=glyph_groups(gray,base);gmap={tuple(g['box']):g for g in gg}
    def bound(row):
        result={}
        for s in row['segments']:
            for c in s['characters']:
                p=c.get('source_glyph_proof')
                if p is None or tuple(p['box'])not in gmap:continue
                g=gmap[tuple(p['box'])]
                if any(g[k]!=p[k]for k in ['height','width','ink_pixels']):continue
                result.setdefault(tuple(g['box']),[]).append(c)
        return {k:v[0]for k,v in result.items()if len(v)==1}
    mm,ss,bb=bound(mobile),bound(server),bound(base)
    selected=[];reviews=[];decisions=[]
    for key,g in gmap.items():
        a,b,prior=mm.get(key),ss.get(key),bb.get(key)
        chosen=copy.deepcopy(prior or a)if prior or a else None
        support=None
        if a and b and a['text']==b['text']and max(a['confidence'],b['confidence'])>=.9 and min(a['confidence'],b['confidence'])>=.4:
            source=b if b['confidence']>=a['confidence']else a
            chosen=copy.deepcopy(source)
            if prior and prior['text']==chosen['text']and prior['confidence']>chosen['confidence']:chosen=copy.deepcopy(prior)
            support={'mobile_score':a['confidence'],'server_score':b['confidence'],
                'text':a['text'],'source_box':g['box'],'selection':'matching_source_glyph_in_two_compacted_model_views',
                'statistically_independent':False,'not_a_calibrated_probability':True}
        elif b and b['confidence']>=.9 and g.get('paired_parenthesis_projection_separation')and (a is None or a['confidence']<.85):
            local=isolated(gray,g,output/f'isolated-{len(decisions):03}')
            if len(local['texts'])==1 and local['texts'][0]==b['text']and local['scores'][0]>=.75:
                chosen=copy.deepcopy(b)
                support={'server_score':b['confidence'],'isolated_mobile':local,
                    'text':b['text'],'source_box':g['box'],'selection':'paired_source_parenthesis_and_isolated_mobile_match_server',
                    'statistically_independent':False,'not_a_calibrated_probability':True}
        if a and b and a['text']!=b['text']:
            reviews.append({'source_box':g['box'],'mobile':{'text':a['text'],'score':a['confidence']},
                'server':{'text':b['text'],'score':b['confidence']},'reason':'different_recognized_character_identities'})
        if chosen:
            chosen['source_glyph_proof']={**g,'glyph_text_independently_verified':False}
            if support:
                chosen['source_cross_view_support']=support
                decisions.append({'text':chosen['text'],'source_box':g['box'],'support':support})
            selected.append(chosen)
    # Start with the unchanged raw mobile punctuation hypotheses. CJK anchors
    # are ordered by actual source ink; punctuation uses its inverse CTC center.
    punctuation=[copy.deepcopy(c)for s in mobile['segments']for c in s['characters']if not cjk(c['text'])]
    tokens=selected+punctuation
    tokens.sort(key=lambda c:position(c,mobile_raw))
    result={**copy.deepcopy(base),'segments':[{'text':''.join(c['text']for c in tokens),'characters':tokens,
        'confidence':None,'box':mobile['segments'][0]['box']if mobile['segments']else []}],
        'text':''.join(c['text']for c in tokens),'source_glyph_groups':gg,
        'cross_view_decisions':decisions,'cross_view_reviews':reviews,
        'mobile_view':mobile_raw['spacing_view'],'server_view':server_raw['spacing_view'],
        'source_pixels_not_modified':True,'text_accuracy_verified':False}
    # The other decoder remains the actual compacted server output; all scores
    # and pixel maps are retained. Typography alone never converts a dash.
    return annotate([result],gray,[server])[0]
