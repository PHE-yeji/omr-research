"""Keep glyph ascenders/descenders outside the dense baseline projection.

Adjacent measured verse baselines and physical staffs bound the expansion.
The source image is never cleaned or modified before OCR.
"""
import collections
import numpy as np
from source_lyric_rows_v2 import find_rows as dense_rows, read_rows


def find_rows(gray, segmentation, ocr):
    rows = dense_rows(gray, segmentation, ocr)
    staffs = []
    for record in segmentation.get('staffs',[]):
        p = np.array([v['source_lines']for v in record['points']])
        staffs.append({'ys':np.median(p[:,:,1],axis=0),
                       'left':float(p[:,:,0].min()),'right':float(p[:,:,0].max())})
    bystaff = collections.defaultdict(list)
    for row in rows:
        bystaff[row['staff_index']].append(row)
    for si, group in bystaff.items():
        staff = staffs[si]
        following = [s['ys'][0] for s in staffs if s['ys'][0]>staff['ys'][-1]+group[0]['unit']
                     and min(s['right'],staff['right'])>max(s['left'],staff['left'])]
        for i,row in enumerate(group):
            u = row['unit']
            lower = max(0,round(staff['ys'][-1]+.8*u))
            upper = min(gray.shape[0],round(min(following,default=gray.shape[0])-.7*u),
                        round(staff['ys'][-1]+11*u))
            if i:
                lower = max(lower,round((group[i-1]['bottom']+row['top'])/2))
            if i+1<len(group):
                upper = min(upper,round((row['bottom']+group[i+1]['top'])/2))
            margin = max(2,round(.65*u))
            original = row['box'][:]
            row['box'][1] = max(lower,row['top']-margin)
            row['box'][3] = min(upper,row['bottom']+margin)
            if row['box'][1]>original[1] or row['box'][3]<original[3]:
                row['box'] = original[:]
                row['source_row_proof']['boundary_conflict_original_retained'] = True
            row['source_row_proof'].update(original_dense_crop=original,
                full_glyph_margin_spaces=.65,
                adjacent_verse_and_physical_staff_boundaries_enforced=True)
    return rows
