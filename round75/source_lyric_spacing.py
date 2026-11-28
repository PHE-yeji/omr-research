"""Compact only fully blank source columns before local OCR; retain inverse map.

This is an experimental recognition view, not an alteration of source images.
No reference text, dictionary correction, or expected syllable count is used.
"""
import copy
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from rapidocr import RapidOCR

_engine=None

def engine():
    global _engine
    if _engine is None:
        _engine=RapidOCR(params={
            'EngineConfig.onnxruntime.intra_op_num_threads':2,
            'EngineConfig.onnxruntime.inter_op_num_threads':2,
            'Global.text_score':0.0,'Global.return_word_box':True,
            'Global.return_single_char_box':True,'Global.log_level':'warning',
            'Global.font_path':'C:/Windows/Fonts/msyh.ttc'})
    return _engine

def compact(crop):
    """Never drop a column containing any nonwhite pixel (including antialias)."""
    white=np.all(crop==255,axis=0)
    starts=np.flatnonzero(white & ~np.r_[False,white[:-1]])
    ends=np.flatnonzero(white & ~np.r_[white[1:],False])+1
    keep=np.ones(crop.shape[1],dtype=bool)
    margin=max(2,round(crop.shape[0]*.10))
    for a,b in zip(starts,ends):
        if b-a>crop.shape[0]*.65:
            keep[a+margin:b-margin]=False
    columns=np.flatnonzero(keep)
    assert np.array_equal(crop[:,~keep],np.full_like(crop[:,~keep],255))
    return crop[:,columns],columns

def recognize_row(source,row,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    source=Path(source);before=hashlib.sha256(source.read_bytes()).hexdigest()
    gray=cv2.imread(str(source),0);xa,ya,xb,yb=row['box']
    crop=gray[ya:yb,xa:xb]
    packed,columns=compact(crop)
    cv2.imwrite(str(out/'compacted.png'),packed)
    np.save(out/'source-x-columns.npy',columns)
    answer=engine()(packed,use_det=False,use_cls=False,use_rec=True)
    (out/'answer-description.txt').write_text(str({'texts':answer.txts,'scores':answer.scores}),encoding='utf-8')
    full_box=np.asarray([[[0,0],[packed.shape[1]-1,0],
                         [packed.shape[1]-1,packed.shape[0]-1],[0,packed.shape[0]-1]]],dtype=np.float32)
    word_boxes=engine().calc_word_boxes(answer.imgs,full_box,answer)
    lines=[]
    if answer.txts is not None:
        for i,(text,score,points) in enumerate(zip(answer.txts,answer.scores,full_box)):
            def original(q):
                q=np.asarray(q,dtype=float).copy()
                q[:,0]=np.interp(q[:,0],np.arange(len(columns)),columns)+xa
                q[:,1]+=ya
                return q.tolist()
            chars=[]
            if len(word_boxes)==len(answer.txts):
                for char,confidence,quad in word_boxes[i]:
                    chars.append({'text':char,'confidence':float(confidence),'box':original(quad),
                        'source_position_basis':'inverse_mapped_CTC_estimate_after_blank_column_compaction'})
            lines.append({'text':text,'confidence':float(score),'box':original(points),'characters':chars})
    result={**copy.deepcopy(row),'text':''.join(r['text']for r in lines),'segments':lines,
        'spacing_view':{'only_blank_source_columns_removed':True,'source':str(source.resolve()),
            'source_sha256':before,'original_width':crop.shape[1],'compacted_width':packed.shape[1],
            'pixel_map':str((out/'source-x-columns.npy').resolve()),'view':str((out/'compacted.png').resolve())},
        'text_accuracy_verified':False}
    assert hashlib.sha256(source.read_bytes()).hexdigest()==before
    (out/'row.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result
