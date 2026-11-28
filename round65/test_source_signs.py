import copy
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

R=Path(__file__).resolve().parents[1];O=R/'round65/sign-source-controls-v1';O.mkdir(exist_ok=False)
sys.path[:0]=[str(R/'round65'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_symbol_owned_chord_clock_v3 import plan
from source_symbol_owned_sign_exclusion import read as exclusion
load=lambda p:json.loads(Path(p).read_text());m=load(R/'round64/actual-complete-satie/manifest.json');row=m['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;args=dict(primary=case/'source.musicxml',tokens=case/'tokens.json',segmentation=stage/'augmented-segmentation.json',beam_graph=stage/'beam-graph.json',candidate=Path(row['candidate_before_document_context']));p=load(R/'round65/page2-plan-v3.json');proposal=p['proposals'][0];rows=proposal['source_rows'];r=next(r for r in rows if r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]);owned=r['pitch_proof']['all_supported_source_signs_excluded']['positively_owned_pixel_exclusions']['independently_owned_actual_accidental_symbols'];g=cv2.imread(str(case/'source.png'),0);seg=load(args['segmentation']);u=load(args['beam_graph'])['unit'];records=[]
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
proof=exclusion(g,r['head'],seg['staffs'][r['staff_index']],u,771,rows,owned);check('current_positive_other_sign_allows_conservative_exclusion',proof is not None and proof['accepted'])
bad=copy.deepcopy(owned);bad[0]['glyph']['source_glyph_sha256']='0'*64
check('forged_owned_glyph_hash_not_trusted',exclusion(g,r['head'],seg['staffs'][r['staff_index']],u,771,rows,bad)is None)
erased=g.copy();x,y,w,h=owned[0]['glyph']['box'];erased[y:y+h,x:x+w]=255
check('erased_owned_glyph_invalidates_cached_ownership',exclusion(erased,r['head'],seg['staffs'][r['staff_index']],u,771,rows,owned)is None)
for name,fontname in [('Bravura','Bravura.otf'),('Leland','Leland.otf')]:
 font=ImageFont.truetype(str(R/'accidental-cnn/fonts'/fontname),round(4*u));glyph=Image.new('L',(160,160),255);ImageDraw.Draw(glyph).text((30,80),chr(0xe262),font=font,fill=0,anchor='ls');a=np.asarray(glyph);yy,xx=np.where(a<140);ink=a[yy.min():yy.max()+1,xx.min():xx.max()+1];baseline=80-yy.min();im=g.copy();top=round(r['head']['center'][1]-baseline);left=775;view=im[top:top+ink.shape[0],left:left+ink.shape[1]];np.minimum(view,ink,out=view);path=O/f'real-sharp-{name}.png';cv2.imwrite(str(path),im);q=plan(image=path,**args);(O/f'real-sharp-{name}.json').write_text(json.dumps(q,indent=2));proposed=[s for b in q['proposals']for s in b['source_rows']if s.get('ordinal')==r['ordinal']];check('actual_'+name+'_sharp_never_silently_becomes_natural',not proposed or all(s['new_pitch']==['D',1,4]and s['pitch_proof'].get('explicit_source_sign',{}).get('alter')==1for s in proposed))
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
