"""Pixel counterfactuals; keep stale model tokens and head/beam hypotheses.

No expected score or reference is loaded. Geometry is taken from the actual
detector output and only the indicated source pixels are changed.
"""
import copy,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build
from source_glyph_ownership import read
OUT=ROOT/'round15/source-controls';OUT.mkdir(exist_ok=True)
C=ROOT/'round14/op45-independent-test/baseline/page-04'
cache=ROOT/'round15/runner-op45-final/page-04'
g=json.loads((cache/'source-events.json').read_text())
s=json.loads((cache/'augmented-segmentation.json').read_text())
b=json.loads((cache/'beam-graph.json').read_text());u=b['unit']
gray=cv2.imread(str(C/'source.png'),0)
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
results=[]
def record(name,expected,actual,**extra):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False,**extra}
    results.append(r);(OUT/'results.json').write_text(json.dumps({'results':results,'all_pass':all(r['pass'] for r in results)},indent=2))
    print(json.dumps(r),flush=True)
def rebuild(name,im):
    path=OUT/(name+'.png');cv2.imwrite(str(path),im)
    v=build(path,C/'source.musicxml',C/'tokens.json',s,b,ROOT/'accidental-cnn/experiment3/model.pt',True)
    (OUT/(name+'.json')).write_text(json.dumps(v,indent=2));return v
def head(graph,hi):
    return next(h for a in graph['attacks'] for h in a['heads'] if h['head_id']==hi)
def erase_box(im,box):
    x,y,w,h=box;cv2.rectangle(im,(x-1,y-1),(x+w+1,y+h+1),255,-1)
boundaries={h['head_id']:h['visible_glyph_classifier'].get('previous_head_left_boundary') for a in g['attacks'] for h in a['heads']}
owned=read(gray,g['attacks'],u,boundaries)
record('original-owned-glyphs-reproduced',sorted((e['head_id'],e['kind']) for e in g['source_owned_accidental_shapes']),sorted((i,e['kind']) for i,e in owned.items()))
for kind in ['sharp','natural']:
    # Choose first actual override whose alter differs from the initial CNN.
    candidates=[h for a in g['attacks'] for h in a['heads'] if h.get('visible_glyph_classifier',{}).get('shape_overrides_head_window') and h['visible_glyph_classifier']['kind']==kind]
    h=candidates[0];hi=h['head_id'];proof=owned[hi];im=gray.copy();erase_box(im,proof['glyph']['box'])
    after=read(im,g['attacks'],u,boundaries)
    record('erase-'+kind+'-withdraws-owned-shape',False,hi in after,head_id=hi)
    v=rebuild('erase-'+kind,im);hh=head(v,hi)
    record('erase-'+kind+'-changes-dependent-alter',True,hh['alter']!=h['alter'],head_id=hi,before_alter=h['alter'],after_alter=hh['alter'],after_classifier=hh['visible_glyph_classifier']['kind'])
# An extra identical proposed head cannot obtain the same physical sign.
a=copy.deepcopy(next(a for a in g['attacks'] if any(h['head_id'] in owned for h in a['heads'])))
h=next(h for h in a['heads'] if h['head_id'] in owned);duplicate=copy.deepcopy(h);duplicate['head_id']=1000000
a['heads']=[h,duplicate];one=read(gray,[a],u,{h['head_id']:boundaries[h['head_id']],1000000:boundaries[h['head_id']]})
record('same-physical-glyph-cannot-own-two-heads',1,len(one))
# Translate the real image and head/boundary geometry by non-staff increments.
dx,dy=37,23;translated=cv2.warpAffine(gray,np.float32([[1,0,dx],[0,1,dy]]),(gray.shape[1]+dx,gray.shape[0]+dy),borderValue=255)
aa=copy.deepcopy(g['attacks'])
for a in aa:
    a['x']+=dx
    for h in a['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
bb={hi:v+dx if v is not None else None for hi,v in boundaries.items()}
shifted=read(translated,aa,u,bb)
record('glyph-ownership-translation-invariant',sorted((i,e['kind']) for i,e in owned.items()),sorted((i,e['kind']) for i,e in shifted.items()))
span=next(v for v in g['octave_spans'] if v.get('hook_box') and v['confirmed'])
for mode in ['hook','dashes','digit']:
    im=gray.copy()
    boxes=[span['hook_box']] if mode=='hook' else span['dash_boxes'] if mode=='dashes' else [span['digit_box']]
    for box in boxes:erase_box(im,box)
    v=rebuild('erase-continuation-'+mode,im)
    tail=max(g['targets'])
    record('erase-continuation-'+mode+'-withdraws-short-free-tail',False,tail in v['targets'],targets=v['targets'])
record('owning-source-unchanged-through-controls',True,all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256'] for e in frozen))
