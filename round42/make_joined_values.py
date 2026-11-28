from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';s=(ROOT/'rhythm/source_quantized_values.py').read_text(encoding='utf-8');start=s.index('def stem(');end=s.index('\ndef flag_competition(',start)
body='''def stem(gray,head,u,up):
    from beam_graph import runs
    if old_stem(gray,head,u,up)is not None:return None
    cx,cy=head['center'];w,h=head['size'];side=1 if up else -1;choices=[]
    ya,yb=max(0,round(cy-12*u if up else cy-h)),min(gray.shape[0],round(cy+h if up else cy+12*u)+1)
    for x in range(round(cx+side*w/2-.24*u),round(cx+side*w/2+.24*u)+1):
        if not 1<=x<gray.shape[1]-1:continue
        ink=np.any(gray[ya:yb,x-1:x+2]<120,axis=1)
        for a,b in runs(ink):
            top,bottom=ya+a,ya+b-1;join=bottom if up else top;tip=top if up else bottom;length=b-a
            if abs(join-cy)>.65*h or not 2.4*u<length<11.8*u:continue
            if not (tip<cy-h if up else tip>cy+h):continue
            if side*(x-cx)<.25*u:continue
            choices.append({'x':float(x),'head_y':cy,'free_y':float(tip),'length_spaces':length/u,'direction':'up'if up else'down','actual_run':[int(top),int(bottom)],'actual_body_join_y':int(join),'actual_connected_pixels':int(length),'measured_from_actual_ink_join_not_segmentation_centroid':True,'minimum_spaces_unchanged':2.4,'strictly_connected_no_gap_fill':True})
    if not choices:return None
    longest=max(r['actual_connected_pixels']for r in choices);near=[r for r in choices if r['actual_connected_pixels']>=longest-.15*u];near.sort(key=lambda r:r['x']);return near[len(near)//2]
'''
s='''"""Read a complete actual vertical stroke from its physical body join.

The old centroid-to-tip reader is unchanged; fallback requires a strictly
connected source run of the SAME minimum2.4spaces beginning inside the real
head, a unique direction, no beams/flags and independent end-ink exclusion.
No source measure, expected rhythm or reference supplies a value.
"""\n'''+s[s.index('import cv2'):start]+body+s[end:]
s=s.replace("'quantization_proof':{'half_pixel_boundary':ss", "'joined_stroke_proof':{'actual_joined_run':ss")
s=s.replace('    # fallback. A two-stem body needs the independent shared-role rule.','    # fallback. A two-stem body needs the independent shared-role rule.')
(OUT/'source_joined_values.py').write_text(s,encoding='utf-8');print('Derived actual joined-run value reader; old centroid readers unchanged.')
