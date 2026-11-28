"""Real source arcs: erasure, breaks, shape competitors and endpoint ownership."""
import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_open_tie_curve import read
from source_tie_sign_exclusion import read as exclude_sign
from octave_lines import staff_lines
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('--side',choices=['start','stop'],required=True);a=ap.parse_args();OUT=ROOT/f'round54/curve-controls-v2-{a.side}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round54/document-tie-plan-v2.json').read_text());p=base['proposals'][0][a.side];row=base['pages'][p['page']-1];case=Path(row['case']);g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());head=p['assignment']['head'];staff=seg['staffs'][p['assignment']['staff_index']];arc=p['source_arc'];u=arc['unit'];records=[]
def test(name,im,expected):
    cv2.imwrite(str(OUT/(name+'.png')),im);r=read(im,head,staff,u,a.side);passed=r['accepted']==expected;records.append({'name':name,'passed':passed,'accepted':r['accepted']});(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
test('actual_open_source_arc',g,True)
profile=arc['pixel_profile'];lo,hi=min(p[0]for p in profile),max(p[0]for p in profile)
def without_arc():
    im=g.copy()
    for x,y,w in profile:
        cy=round(head['center'][1]+arc['side']*y);im[cy-round(w/2)-1:cy+round(w/2)+2,round(x)]=255
    return im
test('erase_all_measured_arc_pixels',without_arc(),False)
for frac in [.2,.5,.8]:
    im=g.copy();x=round(lo+frac*(hi-lo));cy=round(np.interp(x,[r[0]for r in profile],[r[1]for r in profile])*arc['side']+head['center'][1]);im[cy-round(.5*u):cy+round(.5*u)+1,x-round(.15*u):x+round(.15*u)+1]=255;test('break_arc_'+str(frac),im,False)
im=without_arc();y0=round(head['center'][1]+arc['side']*profile[0][1]);y1=round(head['center'][1]+arc['side']*profile[-1][1]);cv2.line(im,(round(lo),y0),(round(hi),y1),0,max(1,round(.15*u)));test('straight_line_competitor',im,False)
im=without_arc();points=[]
for x,y,w in profile:points.append([round(x),round(head['center'][1]+arc['side']*(2*profile[0][1]-y))])
cv2.polylines(im,[np.array(points)],False,0,max(1,round(.15*u)));test('inward_curve_competitor',im,False)
im=without_arc();points=[[round(x),round(head['center'][1]+arc['side']*y)]for x,y,w in profile];cv2.polylines(im,[np.array(points)],False,0,round(.7*u));test('thick_beam_competitor',im,False)
im=g.copy();hx,hy=head['center'];im[round(hy-.6*u):round(hy+.6*u),round(hx-.8*u):round(hx+.8*u)]=255;test('erased_endpoint_head_no_owned_stem',im,False)
ss=arc['actual_stem'];im=g.copy();mid=(ss['head_y']+ss['free_y'])/2;im[round(mid-.45*u):round(mid+.45*u),round(ss['x']-.22*u):round(ss['x']+.22*u)+1]=255;test('broken_endpoint_stem',im,False)
# Real signs must defeat an absence proof even though only positively owned
# head/stem/ledger footprints are masked. All supported classes compete.
for name,code in [('flat',0xe260),('natural',0xe261),('sharp',0xe262),('double_sharp',0xe263),('double_flat',0xe264)]:
    im=Image.fromarray(g);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));ch=chr(code);box=font.getbbox(ch,anchor='ls');x=hx-.8*u-(box[2]-box[0]);ImageDraw.Draw(im).text((x-box[0],hy),ch,font=font,fill=0,anchor='ls');im=np.array(im);r=exclude_sign(im,head,staff,u,min(q['source_lines'][0][0]for q in staff['points']));passed=r is None or not r['accepted'];records.append({'name':'injected_'+name+'_defeats_sign_absence','passed':passed,'exclusion':r});cv2.imwrite(str(OUT/('injected_'+name+'.png')),im);assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))

