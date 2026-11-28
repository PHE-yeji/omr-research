"""Withhold raw dash text that claims only the same proved literal 一 pixels."""
import copy
import numpy as np

def clean(row,gray):
    result=copy.deepcopy(row);removed=[]
    ones=[c for s in row['segments']for c in s['characters']if c['text']=='一'and c.get('source_horizontal_text_support')]
    for segment in result['segments']:
        kept=[]
        for c in segment['characters']:
            if c['text']in ['—','―','_']:
                q=np.asarray(c['box']);xa,xb=int(np.floor(q[:,0].min())),int(np.ceil(q[:,0].max()))
                ya,yb=row['top'],row['bottom']
                if 0<=xa<xb<=gray.shape[1]and 0<=ya<yb<=gray.shape[0]:
                    yy,xx=np.nonzero(gray[ya:yb,xa:xb]<150)
                    eligible=[]
                    if len(yy):
                        xx=xx+xa;yy=yy+ya
                        for one in ones:
                            x0,y0,x1,y1=one['source_glyph_proof']['box']
                            if np.all((x0<=xx)&(xx<x1)&(y0<=yy)&(yy<y1))and len(yy)>=.8*one['source_glyph_proof']['ink_pixels']:
                                eligible.append(one)
                    if len(eligible)==1:
                        removed.append({**c,'source_box_checked':[xa,ya,xb,yb],
                            'same_literal_one_source_box':eligible[0]['box'],
                            'reason':'all_owning_dark_pixels_are_the_same_proved_literal_one_glyph'})
                        continue
            kept.append(c)
        segment['characters']=kept;segment['text']=''.join(c['text']for c in kept)
    result['text']=''.join(s['text']for s in result['segments'])
    result['deferred_same_glyph_dash_hypotheses']=removed
    return result
