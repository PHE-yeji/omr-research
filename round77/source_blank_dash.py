"""Defer an OCR dash after a supported 一 when its whole source region is white."""
import copy
import numpy as np

def clean(row,gray):
    result=copy.deepcopy(row);removed=[]
    for segment in result['segments']:
        kept=[]
        for c in segment['characters']:
            if c['text']in ['—','―','_']and kept and kept[-1]['text']=='一'and kept[-1].get('source_horizontal_text_support'):
                q=np.asarray(c['box']);xa,xb=int(np.floor(q[:,0].min())),int(np.ceil(q[:,0].max()))
                ya,yb=row['top'],row['bottom']
                if 0<=xa<xb<=gray.shape[1]and 0<=ya<yb<=gray.shape[0]and np.all(gray[ya:yb,xa:xb]==255):
                    removed.append({**c,'reason':'entire_original_baseline_region_is_pure_white',
                        'source_box_checked':[xa,ya,xb,yb]});continue
            kept.append(c)
        segment['characters']=kept;segment['text']=''.join(c['text']for c in kept)
    result['text']=''.join(s['text']for s in result['segments'])
    result['deferred_unowned_blank_dashes']=removed
    return result
