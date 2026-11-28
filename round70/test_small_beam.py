"""Actual-source grouped grace evidence, including destructive counterfactuals."""
import argparse,copy,importlib,json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--legacy',action='store_true');a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());row=load(R/'round68/op48-recovered-complete-v1/manifest.json')['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');beams=load(stage/'beam-graph.json');u=beams['unit'];g=cv2.imread(str(case/'source.png'),0);beam=next(q for q in beams['beams']if {130,134,129,122,128}=={h for at in q['attacks']for h in at['head_ids']});si=6;records=[]
def run(im,s=seg):
 if a.legacy:
  from source_consensus_preserved_grace import read
  rows=[p for at in beam['attacks']for h in at['head_ids']if(p:=read(im,s['heads'][h],s['staffs'][si],u))is not None];return {'accepted':len(rows)==5,'rows':rows}
 from source_small_beam_group import read
 return read(im,s,beam,u,si,['G',2,0])
def check(name,ok,reason=None):
 records.append({'name':name,'passed':bool(ok),'reason':reason});(a.out/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
p=run(g);(a.out/'first-source-read.json').write_text(json.dumps(p,indent=2));check('five_actual_small_heads_in_one_beam_proved',p['accepted']and len(p['rows'])==5,p.get('reason'))
if a.legacy:raise AssertionError('Legacy unexpectedly accepted entire group')
check('source_pitch_order_is_E5_F5_E5_D5_E5',[r['pitch']['index']for r in p['rows']]==[37,38,37,36,37]);original=json.dumps(seg,sort_keys=True)
def negative(name,im,s=seg):
 q=run(im,s);(a.out/(name+'.json')).write_text(json.dumps(q,indent=2));check(name,not q['accepted'],q.get('reason'))
for i,r in enumerate(p['rows']):
 x,y=r['head']['center'];w,h=r['head']['size'];im=g.copy();cv2.rectangle(im,(round(x-w/2-2),round(y-h/2-2)),(round(x+w/2+2),round(y+h/2+2)),255,-1);negative('erased_head_'+str(i),im)
 sx=round(r['stem']['x']);yy=round((r['stem']['free_y']+y)/2);im=g.copy();cv2.rectangle(im,(sx-4,yy-4),(sx+4,yy+4),255,-1);negative('cut_stem_'+str(i),im)
im=g.copy();rail=p['actual_rail'];x=round((rail['x_start']+rail['x_end'])/2);y=round(rail['slope']*x+rail['intercept']);cv2.rectangle(im,(x-8,y-6),(x+8,y+6),255,-1);negative('cut_actual_beam',im)
check('source_segmentation_unmodified',original==json.dumps(seg,sort_keys=True));check('no_fixed_performance_time_or_tuplet_claimed',p['no_fixed_performance_time_or_tuplet_claimed']);(a.out/'positive.json').write_text(json.dumps(p,indent=2));(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
