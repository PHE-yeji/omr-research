"""Counterfactual actual-pixel controls for complete ledger-column evidence."""
import argparse,copy,json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_complete_ledger_columns import candidates,complete
load=lambda p:json.loads(Path(p).read_text());ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);m=load(R/'round68/op48-recovered-complete-v1/manifest.json');row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);p=load(O/'ordinary-ledger-probe-v1.json')['rows'][0];points=[p['attention']];si=p['staff_index'];clef=p['clef'][0];records=[]
def probe(im,s=seg,staff_index=si,cp=clef):
 groups=candidates(im,s,staff_index,points,u,cp);return [{'rows':rr,'proof':complete(im,rr,s['staffs'][staff_index],u)}for rr in groups]
def check(name,ok,extra=None):
 records.append({'name':name,'passed':bool(ok),'details':extra});(a.out/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
positive=probe(g);good=[q for q in positive if q['proof']['accepted']];check('actual_two_head_column_is_complete',len(good)==1 and sorted(r['geometry']['index']for r in good[0]['rows'])==[7,14]);bodies=good[0]['rows'];before=json.dumps(seg,sort_keys=True)
def negative(name,im,s=seg):
 q=probe(im,s);(a.out/(name+'.json')).write_text(json.dumps(q,indent=2));cv2.imwrite(str(a.out/(name+'.png')),im[630:875,2095:2190]);check(name,not any(p['proof']['accepted']and sorted(r['geometry']['index']for r in p['rows'])==[7,14]for p in q),[p['proof'].get('reason')for p in q])
for i,r in enumerate(bodies):
 im=g.copy();x,y=r['head']['center'];w,h=r['head']['size'];cv2.rectangle(im,(round(x-w/2-2),round(y-h/2-2)),(round(x+w/2+2),round(y+h/2+2)),255,-1);negative(f'erased_head_{i}',im)
 im=g.copy();s=r['stem'];x=round(s['x']);yy=round((s['free_y']+min(v['head']['center'][1]for v in bodies))/2);cv2.rectangle(im,(x-4,yy-5),(x+4,yy+5),255,-1);negative(f'cut_stem_{i}',im)
for i,line in enumerate(bodies[0]['ledger_chain']['strokes']):
 im=g.copy();yy=round(line['y']);x=round(bodies[0]['head']['center'][0]);cv2.rectangle(im,(x-28,yy-3),(x+28,yy+3),255,-1);negative(f'erased_intervening_ledger_{i+1}',im)
im=g.copy();x,y=bodies[0]['head']['center'];cv2.circle(im,(x-14,y-38),3,0,-1);negative('additional_unowned_ink',im)
s=copy.deepcopy(seg);del s['heads'][bodies[0]['id']];negative('bottom_head_missing_from_segmentation',g,s)
s=copy.deepcopy(seg);del s['heads'][bodies[1]['id']];negative('upper_head_missing_from_segmentation',g,s)
q=probe(g,seg,si,['G',2,0]);check('contradictory_clef_does_not_certify_C1',[r['geometry']['index']for group in q if group['proof']['accepted']for r in group['rows']]!=[7,14])
check('source_proposals_not_mutated',before==json.dumps(seg,sort_keys=True));check('no_expected_pitch_or_count_used',not good[0]['proof']['expected_pitch_or_count_used']and not good[0]['proof']['reference_used']);(a.out/'positive.json').write_text(json.dumps(good[0],indent=2));(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
