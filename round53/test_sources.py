"""Actual whole-page image counterfactuals; never load an evaluation reference."""
import argparse,copy,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round53'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_stem_chord_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round53/source-controls-v1-{a.shard}';OUT.mkdir(exist_ok=False)
load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/'round53/stem-chord-plan-v2.json');p=base['proposals'][0];g=cv2.imread(base['source_inputs'][0]['path'],0);case=ROOT/'round52/actual-complete-schumann-v3/baseline/page-01';folder=ROOT/'round52/actual-complete-schumann-v3/page-01/page-01';seg=load(folder/'augmented-segmentation.json');u=p['unit'];records=[];images=[]
def erase(box):
    im=g.copy();x,y,w,h=map(round,box);im[y:y+h,x:x+w]=255;return im
def glyph(code,cx,cy,size):
    im=Image.fromarray(g);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(size*u));ch=chr(code);box=font.getbbox(ch,anchor='ls');ImageDraw.Draw(im).text((cx-(box[0]+box[2])/2,cy-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');return np.asarray(im)
images.append(('actual_complete_chords',g,'positive'))
for kind in ['whole','filled']:
    r=next(r for r in p['source_rows']if r.get('split_body')and r['shape_proof']['kind']==kind);x,y=r['head']['center'];images.append(('erase_adjacent_'+kind,erase([x-.7*u,y-.55*u,1.4*u,1.1*u]),'abstain'))
for name,staff in [('upper_shared_stem','1'),('lower_shared_stem','2')]:
    attack=next(t for s in p['source_streams']if s['staff']==staff for t in s['attacks']if len(t['heads'])>1);r=next(r for r in p['source_rows']if r['id']==attack['heads'][0]);s=r['value']['stem'];y=(s['head_y']+s['free_y'])/2;images.append(('erase_'+name,erase([s['x']-.22*u,y-.5*u,.44*u,u]),'abstain'))
r=next(r for r in p['source_rows']if r['source_dots']);d=r['source_dots'][0]
# Source dot reader stores x/y/width/height in an independently measured box.
box=d['box']if isinstance(d,dict)else d[:4];images.append(('erase_actual_dot',erase(box),'abstain'))
a0=next(a for s in p['source_streams']for a in s['attacks']if a['rest']);images.append(('erase_actual_rest',erase(a0['proof']['proof']['box']),'abstain'))
r=next(r for r in p['source_rows']if r['value'].get('flag'));images.append(('erase_actual_flag',erase(r['value']['flag']['source_box']),'abstain'))
line=p['source_rails'][0]['actual_rail'];x=(line['x_start']+line['x_end'])/2;y=line['slope']*x+line['intercept'];images.append(('break_actual_rail',erase([x-5,y-.45*u,10,.9*u]),'abstain'))
line=p['source_full_beam_groups'][0]['source_rail_group'];x=(line['x_start']+line['x_end'])/2;y=line['slope']*x+line['intercept'];images.append(('insert_printed_triplet',glyph(0xe883,x,y-1.3*u,2),'abstain'))
images.append(('insert_additional_quarter_rest',glyph(0xe4e5,855,593,4),'abstain'))
r=next(r for r in p['source_rows']if r.get('pitch_proof'));x,y=r['head']['center'];images.append(('insert_actual_sharp',glyph(0xe262,x-.95*u,y,4),'sharp_or_abstain'))
for name,image,expected in images[a.shard::2]:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);start=time.time();result=plan(path,case/'source.musicxml',case/'tokens.json',seg,u,Path(base['candidate']));found=[q for q in result['proposals']if q['measure']==p['measure']];passed=bool(found)if expected=='positive'else not found
    if expected=='sharp_or_abstain':passed=not found or any(q['new_pitch']==['F',1,2]and q['pitch_proof'].get('explicit_source_sign')for q in found[0]['source_rows']if q.get('pitch_proof'))
    row={'name':name,'expected':expected,'passed':bool(passed),'proposed_measures':[q['measure']for q in result['proposals']],'seconds':round(time.time()-start,2),'review':result['review']};records.append(row);(OUT/(name+'.json')).write_text(json.dumps(result,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True)
    if not passed:raise AssertionError(name)
(OUT/'results.json').write_text(json.dumps({'all_passed':all(r['passed']for r in records),'passed':sum(r['passed']for r in records),'total':len(records),'records':records},indent=2))
