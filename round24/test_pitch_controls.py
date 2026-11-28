"""Actual pixel controls for source ledger correction and staff calibration."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_identity_pitch import plan
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round24/pitch-controls';OUT.mkdir(exist_ok=True);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];model=ROOT/'accidental-cnn/experiment3/model.pt';gray=cv2.imread(str(C/'source.png'),0);base=json.loads((ROOT/'round24/pitch-v1/plan.json').read_text());changes=[p for p in base['proposals']if p['local_ledger_staff_evidence']];tokens={p['token_index']for p in changes};assert len(changes)==3;rows=[];u=b['unit']
def get(file):return plan(file,C/'source.musicxml',C/'tokens.json',s,b,sp,model)
def run(name,image,ti,expected):
    file=OUT/(name+'.png');cv2.imwrite(str(file),image);p=get(file);present=ti in{v['token_index']for v in p['proposals']};r={'name':name,'token':ti,'expected':expected,'actual':present,'pass':present==expected,'actual_source_pixels':True,'reference_used':False};rows.append(r);print(json.dumps(r),flush=True)
for change in changes:
    ti=change['token_index'];hi=change['head_id'];head=s['heads'][hi];x,y=head['center'];ledger=change['local_ledger_staff_evidence']['source_ledger'];beam=b['beams'][change['beam_id']];attack=next(a for a in beam['attacks']if hi in a['head_ids'])
    im=gray.copy();cv2.rectangle(im,(round(x-.65*u),round(y-.45*u)),(round(x+.65*u),round(y+.45*u)),255,-1);run('erase-head-'+str(ti),im,ti,False)
    im=gray.copy();yy=round(ledger['y']);im[yy-3:yy+4,round(x-.8*u):round(x+.8*u)]=255;run('erase-real-ledger-'+str(ti),im,ti,False)
    im=gray.copy();sx=round(attack['stem_x']);by=beam['slope']*sx+beam['intercept'];mid=round((y+by)/2);cv2.rectangle(im,(sx-3,mid-round(.4*u)),(sx+3,mid+round(.4*u)),255,-1);run('erase-actual-stem-'+str(ti),im,ti,False)
    im=gray.copy();rail=change['actual_beam']['actual_rails'][1];x1,x2=change['actual_beam']['source_stem_span'];cv2.line(im,(round(x1),round(rail['slope']*x1+rail['intercept'])),(round(x2),round(rail['slope']*x2+rail['intercept'])),255,round(rail['thickness']+3));run('erase-complete-rail-'+str(ti),im,ti,False)
change=changes[0];x,y=s['heads'][change['head_id']]['center'];
for index,sy in enumerate(change['local_ledger_staff_evidence']['actual_staff_lines']):
    im=gray.copy();yy=round(sy);im[yy-3:yy+4,round(x-5*u):round(x+5*u)]=255;run('erase-ruler-line-'+str(index),im,change['token_index'],False)
# Insert a real printed natural into the candidate sign window. A repeated
# source lattice must not override a newly visible accidental.
g=json.loads((CACHE/'source-events.json').read_text());glyph=next(h['visible_glyph_classifier']['isolated_source_shape']['glyph']for a in g['attacks']for h in a['heads']if h.get('visible_glyph_classifier',{}).get('kind')=='natural'and h.get('visible_glyph_classifier',{}).get('isolated_source_shape'));xa,ya,w,height=glyph['box'];patch=gray[ya:ya+height,xa:xa+w];im=gray.copy();xx=round(x-1.35*u);yy=round(y-(glyph['pitch_y']-ya));im[yy:yy+height,xx:xx+w]=np.minimum(im[yy:yy+height,xx:xx+w],patch);run('insert-real-natural',im,change['token_index'],False)
run('unmodified',gray,change['token_index'],True);im=gray.copy();im[:20,:20]=255;run('erase-empty-paper',im,change['token_index'],True)
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows)};(OUT/'results.json').write_text(json.dumps(result,indent=2));assert result['all_passed']
