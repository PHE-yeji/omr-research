"""Split staff-relative text hypotheses on measured source ink baselines.

This module proposes rows only where a Chinese OCR hypothesis already exists.
It does not prove exhaustive lyric coverage or classify every row as lyrics.
"""
from pathlib import Path
import json
import cv2
import numpy as np


def find_rows(gray, segmentation, ocr):
    staffs = segmentation.get('staffs',[])
    info = []
    for si, staff in enumerate(staffs):
        p = np.array([v['source_lines'] for v in staff['points']])
        ys = np.median(p[:,:,1],axis=0)
        info.append({'index':si,'ys':ys,'unit':float(np.median(np.diff(ys))),
                     'left':float(p[:,:,0].min()),'right':float(p[:,:,0].max())})
    out = []
    for staff in info:
        u = staff['unit']
        if len(staff['ys'])!=5 or u<=0:
            continue
        below = [s for s in info if s['ys'][0] > staff['ys'][-1]+u
                 and min(staff['right'],s['right']) > max(staff['left'],s['left'])]
        next_top = min((s['ys'][0] for s in below),default=gray.shape[0])
        xa,xb = max(0,round(staff['left'])),min(gray.shape[1],round(staff['right']))
        ya,yb = max(0,round(staff['ys'][-1]+.8*u)),min(gray.shape[0],round(next_top-.7*u),round(staff['ys'][-1]+11*u))
        if xb<=xa or yb<=ya:
            continue
        proposals = []
        for line in ocr['lines']:
            if not any('\u4e00'<=c<='\u9fff' for c in line['text']):
                continue
            q = np.asarray(line['box'])
            if q[:,1].max()<ya or q[:,1].min()>yb or q[:,0].max()<xa or q[:,0].min()>xb:
                continue
            if min(yb,q[:,1].max())-max(ya,q[:,1].min())<.5*u:
                continue
            proposals.append(line)
        if not proposals:
            continue
        ink = gray[ya:yb,xa:xb]<150
        components,labels,stats,_ = cv2.connectedComponentsWithStats(ink.astype('uint8'))
        selected = [i for i,(_,_,w,h,area) in enumerate(stats) if i and .12*u<=h<=3*u and w<=3*u and area>=.02*u*u]
        text_ink = np.isin(labels,selected)
        counts = text_ink.sum(axis=1)
        support = counts > max(5, .006*(xb-xa))
        # Close tiny vertical holes within a character, never across verse gaps.
        support = cv2.morphologyEx(support.astype('uint8')[:,None],cv2.MORPH_CLOSE,
                                  np.ones((max(1,round(.15*u)),1),np.uint8))[:,0]>0
        starts = np.flatnonzero(support & ~np.r_[False,support[:-1]])
        ends = np.flatnonzero(support & ~np.r_[support[1:],False])+1
        for a,b in zip(starts,ends):
            top,bottom = int(ya+a),int(ya+b)
            if not .55*u <= b-a <= 3*u:
                continue
            owners = [line['id'] for line in proposals if min(bottom,max(p[1]for p in line['box']))
                      -max(top,min(p[1]for p in line['box']))>.45*(bottom-top)]
            if not owners:
                continue
            margin = max(2,round(.2*u))
            out.append({'staff_index':staff['index'],'unit':u,'top':top,'bottom':bottom,
                        'box':[xa,max(ya,top-margin),xb,min(yb,bottom+margin)],
                        'ocr_proposal_ids':owners,'source_row_proof':{'ink_height':bottom-top,
                        'horizontal_ink_peak':int(counts[a:b].max()),'long_notation_components_excluded_from_projection_only':True,'source_pixels_not_modified':True},
                        'role':'lyric_row_candidate','lyric_role_verified':False})
    out.sort(key=lambda r:(r['top'],r['staff_index']))
    for i,row in enumerate(out):
        row['row_id'] = i
    return out


def read_rows(gray, rows, engine, output):
    output = Path(output)
    output.mkdir(parents=True,exist_ok=True)
    result = []
    for index, row in enumerate(rows):
        xa,ya,xb,yb = row['box']
        crop = gray[ya:yb,xa:xb]
        target = output/f'row-{index:03}.png'
        cv2.imwrite(str(target),crop)
        answer = engine(crop)
        lines = []
        if answer.txts is not None:
            for i,(text,confidence,points) in enumerate(zip(answer.txts,answer.scores,answer.boxes)):
                box = np.asarray(points)+[xa,ya]
                chars = []
                if len(answer.word_results)==len(answer.txts):
                    for char,score,quad in answer.word_results[i]:
                        q = np.asarray(quad)+[xa,ya]
                        chars.append({'text':char,'confidence':float(score),'box':q.tolist(),
                                      'source_position_basis':'CTC_estimate_in_single_source_baseline'})
                lines.append({'text':text,'confidence':float(confidence),'box':box.tolist(),'characters':chars})
        lines.sort(key=lambda l:min(p[0]for p in l['box']))
        full = {**row,'text':''.join(l['text'] for l in lines),'segments':lines,
                'crop':str(target.resolve()),'text_accuracy_verified':False}
        result.append(full)
        (output/'progress.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result
