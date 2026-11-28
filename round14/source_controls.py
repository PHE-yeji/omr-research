"""Actual source counterfactuals for new long-stem/ledger/glyph/chord rules.

Keep original tokens and segmentation; never read reference answers. Save
both failed and passing controls. New-stem tests retain stale raw hypotheses.
"""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_endpoints import recover_long_stems
from beam_groups import consolidate
from broken_natural import read as natural
from ledger_pitch import read as ledger
from source_prefix_chords import repair as prefix
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
OUT=ROOT/'round14/source-controls';OUT.mkdir(exist_ok=True);results=[]
owned=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in owned]
(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
def record(name,expected,actual,extra=None):
    row={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False}
    if extra:row.update(extra)
    results.append(row);(OUT/'results.json').write_text(json.dumps({'results':results,'all_pass':all(r['pass']for r in results)},indent=2));print(json.dumps(row),flush=True)
def load(page):
    p=json.loads((ROOT/'round14'/f'page-{page:02}-probe.json').read_text());case=Path(p['case']);cache=Path(p['cache'])
    return p,case,json.loads((cache/'augmented-segmentation.json').read_text()),json.loads((cache/'raw-beam-graph.json').read_text()),cv2.imread(str(case/'source.png'),0)
# Long missing-stem case on p4. The endpoint-refined reference is an actual
# detector output, not an expected music sequence.
p,c,ss,raw,gray=load(4);u=raw['unit'];target=json.loads((ROOT/'round14/page-04-endpoint-raw.json').read_text())
new=next(h for h in target['recovered_actual_long_stems']if h['long_stem_length_spaces']>15)
bid,hi=new['beam_id'],new['head_id'];subset={**raw,'beams':[copy.deepcopy(raw['beams'][bid])]}
base=recover_long_stems(gray,subset,ss);record('original-long-stem-recovered',True,any(h['head_id']==hi for h in base['recovered_actual_long_stems']))
# Erase a central segment of that actual long source stem. Same candidate
# heads, source geometry and old model tokens remain in memory.
im=gray.copy();hx,hy=new['head_center'];sx=new['head_contact_x'];ex,ey=new['stem_x'],new['beam_y']
pts=[]
for f in [.35,.65]:pts.append((round(sx+f*(ex-sx)),round(hy+f*(ey-hy))))
cv2.line(im,pts[0],pts[1],255,max(5,round(.4*u)));cv2.imwrite(str(OUT/'erase-long-stem.png'),im)
v=recover_long_stems(im,subset,ss);record('erase-long-stem-refuses-recovery',False,any(h['head_id']==hi for h in v['recovered_actual_long_stems']))
im=gray.copy();cv2.ellipse(im,(round(hx),round(hy)),(round(.65*u),round(.4*u)),0,0,360,255,-1);cv2.imwrite(str(OUT/'erase-long-head.png'),im)
v=recover_long_stems(im,subset,ss);record('erase-long-head-refuses-recovery',False,any(h['head_id']==hi for h in v['recovered_actual_long_stems']))
# The p14 pseudo rail is crossed by actual stems, rather than terminating
# them. A stale candidate graph cannot cause it to win source ownership.
p,c,ss,raw,gray=load(14);u=raw['unit'];pseudo=next(b for b in raw['beams']if abs(b['slope'])<.05 and b['x_end']-b['x_start']>40*u and b['attack_count']>15)
sub={**raw,'beams':[pseudo]};r=recover_long_stems(gray,sub,ss)
record('through-stem-pseudo-rail-rejected',True,len(r['rejected_through_stem_contacts'])>=.7*sum(len(a['heads'])for a in pseudo['attacks']),
       {'contacts_rejected':len(r['rejected_through_stem_contacts'])})
# Existing correct staff and note identities, only actual initial chord ink
# decides whether a fragmented voice may be regrouped.
g=json.loads((ROOT/'round14/endpoint-v7/page-14/source-events.json').read_text());tt=json.loads((c/'tokens.json').read_text());nn,reject=align(ET.parse(c/'source.musicxml').getroot(),tt);assert not reject
aa,_=assign(nn,ss,g['octave_spans'],gray,2,{1:0},written_index)
def prefix_test(image):
    original=copy.deepcopy(g)
    # Restore actual model-derived XML identities prior to new regrouping.
    note_by_token={n['token']['token_index']:n for n in nn}
    chordroot=None;root_by_token={}
    for i,n in enumerate(nn):
        if not n['chord']:chordroot=i
        root_by_token[n['token']['token_index']]=chordroot
    for e in original['extra_events']:
        if e['kind']!='preserved_note':continue
        n=note_by_token[e['token']['token_index']]
        e.update(node_xml=ET.tostring(n['node'],encoding='unicode'),source_voice=n['voice'],
            source_chord_group=root_by_token[e['token']['token_index']],chord=n['chord'])
    return prefix(original,nn,aa,image,u)['source_prefix_chord_repairs']
record('original-initial-chord-regrouped',1,len(prefix_test(gray)))
im=gray.copy();pr=g['source_prefix_chord_repairs'][0]
for x,y in pr['actual_head_centers']:cv2.ellipse(im,(round(x),round(y)),(round(.7*u),round(.4*u)),0,0,360,255,-1)
cv2.imwrite(str(OUT/'erase-prefix-heads.png'),im);record('erase-prefix-heads-refuses-regrouping',0,len(prefix_test(im)))
# Ledger-ruler control changes only actual nearby ledger ink.
p,c,ss,raw,gray=load(4);u=raw['unit'];head=ss['heads'][148];staff=ss['staffs'][5];first=ledger(head,staff,('F',4,0),gray)
record('actual-nearest-ledger-ruler-used',True,first['evidence']['method']=='nearest_actual_ledger_with_five_line_ruler')
im=gray.copy();x,y=head['center']
for anchor in first['evidence']['ledger_strokes']:
    cy=round(anchor['y']);cv2.rectangle(im,(round(x-.7*u),cy-3),(round(x+.7*u),cy+3),255,-1)
cv2.imwrite(str(OUT/'erase-ledger-anchors.png'),im);second=ledger(head,staff,('F',4,0),im)
record('erased-ledger-not-used-as-ruler',False,second['evidence']['method']=='nearest_actual_ledger_with_five_line_ruler')
# Worn natural's independently visible components.
p,c,ss,raw,gray=load(7);u=raw['unit'];h=next(h for a in json.loads((ROOT/'round14/endpoint-v7/page-07/source-events.json').read_text())['attacks']for h in a['heads']if h['head_id']==351)
center=h['center'];left=h['visible_glyph_classifier']['previous_head_left_boundary'];proof=natural(gray,center,u,left)
record('original-worn-natural-topology',True,proof is not None)
for i,bar in enumerate(proof['crossbars']):
    im=gray.copy();x,y,w,height=bar;cv2.rectangle(im,(x-1,y-1),(x+w+1,y+height+1),255,-1);cv2.imwrite(str(OUT/f'erase-natural-crossbar-{i}.png'),im)
    record(f'erase-natural-crossbar-{i}-refuses-natural',False,natural(im,center,u,left)is not None)
im=gray.copy();x,y,w,height=proof['crossbars'][0];cv2.rectangle(im,(x-2,round(y-.55*u)),(x+5,round(y-.08*u)),255,-1)
cv2.imwrite(str(OUT/'erase-natural-upper-left.png'),im);record('erase-upper-left-fragment-refuses-natural',False,natural(im,center,u,left)is not None)
im=gray.copy();x,y,w,height=proof['crossbars'][0];cv2.line(im,(x+w-3,round(y-.5*u)),(x+w-3,round(y-.12*u)),0,2)
cv2.imwrite(str(OUT/'add-sharp-competing-stem.png'),im);record('competing-upper-right-stem-refuses-natural',False,natural(im,center,u,left)is not None)
dx,dy=37,23;im=cv2.warpAffine(gray,np.float32([[1,0,dx],[0,1,dy]]),(gray.shape[1]+dx,gray.shape[0]+dy),borderValue=255)
record('translated-worn-natural-preserved',True,natural(im,[center[0]+dx,center[1]+dy],u,left+dx)is not None)
assert all(hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']for f in frozen)
assert all(r['pass']for r in results)
