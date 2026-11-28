"""Independent context-removal tests of the actual complete source chord."""
import json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round53'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_stem_chord_clock import plan
OUT=ROOT/'round53/context-source-controls';OUT.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/'round53/stem-chord-plan-v2.json');p=base['proposals'][0];u=p['unit'];g=cv2.imread(base['source_inputs'][0]['path'],0);case=ROOT/'round52/actual-complete-schumann-v3/baseline/page-01';folder=ROOT/'round52/actual-complete-schumann-v3/page-01/page-01';seg=load(folder/'augmented-segmentation.json');records=[];cases=[]
def erase(box):
    im=g.copy();x,y,w,h=map(round,box);im[y:y+h,x:x+w]=255;return im
r=next(r for r in p['source_rows']if r.get('split_body')and r['shape_proof']['kind']=='filled');s=r['value']['stem'];lo,hi=sorted([s['head_y'],s['free_y']]);mid=(lo+hi)/2;cases.append(('erase_quarter_connected_stem',erase([s['x']-.22*u,mid-.5*u,.44*u,u])))
r=next(r for r in p['source_rows']if r['staff']=='1'and r['step']=='F'and r['octave']==3);ledger=r['geometry']['evidence']['ledger_strokes'][0];x=r['head']['center'][0];cases.append(('erase_independent_ledger_anchor',erase([x-1.2*u,ledger['y']-.15*u,2.4*u,.3*u])))
cases.append(('erase_actual_upper_meter_numerator',erase(p['source_meters'][0]['upper']['box'])))
cases.append(('erase_actual_header_flat',erase(p['source_keys'][0]['source_glyphs'][0]['box'])))
cases.append(('erase_independent_header_clef',erase(p['source_keys'][0]['source_clef']['box'])))
for name,image in cases:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);start=time.time();result=plan(path,case/'source.musicxml',case/'tokens.json',seg,u,Path(base['candidate']));found=[q for q in result['proposals']if q['measure']==p['measure']];passed=not found;row={'name':name,'passed':passed,'seconds':round(time.time()-start,2),'proposed_measures':[q['measure']for q in result['proposals']],'review':result['review']};records.append(row);(OUT/(name+'.json')).write_text(json.dumps(result,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True)
    if not passed:raise AssertionError(name)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))
