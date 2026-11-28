import argparse,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_grace_chord_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v2');a=ap.parse_args();OUT=ROOT/f'round57/source-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);b=json.loads((ROOT/'round57/page1-body-plan-v5.json').read_text());q=next(q for q in b['proposals']if q['preserved_graces']);mi=q['measure'];u=q['unit'];g=cv2.imread(b['inference_inputs']['image'],0);rows={r['id']:r for r in q['source_rows']};r=next(r for r in q['source_rows']if r['ordinal']is None);gr=q['preserved_graces'][0];nh=q['source_nonhead_exclusions'][0];cases=[('actual_complete_bar',g,True)]
def erased(box):
    im=g.copy();x,y,w,h=map(round,box);im[y:y+h,x:x+w]=255;return im
for name,row in [('missing_chord_head',r),('owned_chord_peer',rows[r['owned_chord_peer']]),('grace_body',gr)]:
    x,y=row['head']['center'];cases.append(('erase_'+name,erased([x-.65*u,y-.5*u,1.3*u,u]),False))
for name,ss in [('common_chord_stem',r['value']['stem']),('grace_stem',gr['source_grace_proof']['source_flag']['proof']['source_stem'])]:
    y=(ss['head_y']+ss['free_y'])/2;cases.append(('break_'+name,erased([ss['x']-.2*u,y-.3*u,.4*u,.6*u]),False))
ss=gr['source_grace_proof']['source_flag']['proof']['source_stem'];cases.append(('erase_grace_flag',erased([ss['x']+.17*u,ss['free_y']-.3*u,1.2*u,1.6*u]),False))
for name,box in [('dot',r['source_dots'][0]),('clef',q['source_keys'][1]['source_clef']['box']),('key',q['source_keys'][1]['source_glyphs'][0]['box']),('curve',nh['proof']['actual_curve']['source_box'])]:cases.append(('erase_'+name,erased(box),False))
rail=q['source_rails'][-1]['actual_rail'];x=(rail['x_start']+rail['x_end'])/2;y=rail['slope']*x+rail['intercept'];cases.append(('break_actual_rail',erased([x-.2*u,y-.5*u,.4*u,u]),False))
rest=next(a for s in q['source_streams']for a in s['attacks']if a['rest']);cases.append(('erase_rest',erased(rest['proof']['proof']['box']),False))
from source_adjacent_whole import templates
t=next(t for t in templates(round(u,1))if t['kind']=='filled'and t['font']=='Bravura.otf'and t['scale']==1.)['ink'];im=g.copy();h,w=t.shape;x,y=nh['head']['center'];x=round(x)-w//2;y=round(y)-h//2;im[y:y+h,x:x+w][t>0]=0;cases.append(('real_head_on_curve',im,False))
beam=q['source_full_beam_groups'][0]['source_rail_group'];x=(beam['x_start']+beam['x_end'])/2;y=beam['slope']*x+beam['intercept'];font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(2*u));ch=chr(0xe883);box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);ImageDraw.Draw(im).text((x-(box[0]+box[2])/2,y-1.3*u-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');cases.append(('printed_tuplet3',np.array(im),False))
font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));ch=chr(0xe262);box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);hx,hy=r['head']['center'];ImageDraw.Draw(im).text((hx-u-box[2],hy),ch,font=font,fill=0,anchor='ls');cases.append(('actual_sharp_on_missing_chord',np.array(im),False))
records=[]
for name,image,expected in cases[a.shard::2]:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);args={k:Path(v)for k,v in b['inference_inputs'].items()};args['image']=path;t=time.time();p=plan(**args,candidate=Path(b['candidate']));found=[q for q in p['proposals']if q['measure']==mi];passed=bool(found)==expected;row={'name':name,'passed':passed,'proposed':[q['measure']for q in p['proposals']],'seconds':round(time.time()-t,2)};records.append(row);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
