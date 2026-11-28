import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round39'),str(ROOT/'rhythm'),str(ROOT/'round9')]
from source_contested_clock import plan
from source_contested_export import apply
from source_contested_support import detached_quarter
from run_checks import schema
from lxml import etree
run=ROOT/'round38/entrypoint-final';case=run/'baseline/page-01';folder=run/'page-01';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];base=json.loads((ROOT/'round39/plan.json').read_text());assert len(base['proposals'])==1;p=base['proposals'][0];assert p['measure']==13 and p['complete_stream_lengths']==['4','4','4'];contest=p['contests'][0];head=seg['heads'][contest['head_id']];rows=[]
def ok(name):rows.append({'name':name,'passed':True})
ok('actual_source_single_role_and_three_independent_complete_clocks')
variations={}
g=gray.copy();x,y=head['center'];g[round(y-.7*u):round(y+.7*u),round(x-u):round(x+u)]=255;variations['erase_contested_head']=g
g=gray.copy();s=contest['sole_actual_stem'];a,b=sorted([s['free_y'],s['head_y']]);g[round(a+.5*u):round(b-.5*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations['erase_contested_stem']=g
g=gray.copy();x,y=head['center'];cv2.line(g,(round(x-head['size'][0]/2),round(y)),(round(x-head['size'][0]/2),round(y+3.5*u)),0,max(2,round(.1*u)));variations['second_physical_stem_blocks_deletion']=g
g=gray.copy();x,y,w,h=p['source_rests'][0]['proof']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations['erase_independent_rest']=g
g=gray.copy();r=next(r for r in p['source_rows']if r['value'].get('flag'));f=r['value']['flag'];x,y,w,h=f.get('source_box',f.get('actual_flag_box'));g[y:y+h,x:x+w]=255;variations['erase_actual_fast_flag']=g
g=gray.copy();r=p['source_rails'][0]['actual_rail'];print('rail-fields',list(r),flush=True)
# An actual internal stem removal also breaks independently proved rails.
r=next(r for r in p['source_rows']if r['value']['beam_level']==2 and not r['value'].get('flag'));s=r['value']['stem'];a,b=sorted([s['free_y'],s['head_y']]);g[round(a+.4*u):round(b-.4*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations['erase_other_fast_stem']=g
g=gray.copy();r=next(r for r in p['source_rows']if r['staff']=='2'and r['type']=='quarter');s=r['value']['stem'];a,b=sorted([s['free_y'],s['head_y']]);g[round(a+.4*u):round(b-.4*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations['erase_independent_slow_stem']=g
for name,g in variations.items():
    f=OUT/(name+'.png');cv2.imwrite(str(f),g);r=plan(f,primary,tokens,seg,u);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));assert not r['proposals'],name;ok(name)
dupe=copy.deepcopy(seg);dupe['heads'].append(copy.deepcopy(head));r=plan(image,primary,tokens,dupe,u);assert not r['proposals'];ok('duplicate_source_head_blocks_unique_ownership')
blank=OUT/'blank.png';cv2.imwrite(str(blank),gray*0+255);assert not plan(blank,primary,tokens,seg,u)['proposals'];ok('blank_source_blocks_deletion')
candidate=ROOT/'round38/full-entrypoint-assembled.musicxml';positive=OUT/'positive.musicxml';a=apply(base,candidate,positive);assert len(a['changes'])==1 and len(a['removed_events'])==1;schema().assertValid(etree.parse(str(positive)));ok('positive_exactly_one_proved_surplus_schema_valid')
again=OUT/'again.musicxml';a=apply(base,positive,again);assert not a['changes']and positive.read_bytes()==again.read_bytes();ok('replay_preserves_bytes')
def added_annotation(m):
    n=next(n for n in m.findall('note')if n.findtext('pitch/step')=='G'and n.findtext('pitch/octave')=='4'and n.findtext('type')=='16th');nn=n.find('notations')
    if nn is None:nn=ET.SubElement(n,'notations')
    ET.SubElement(nn,'slur',type='start',number='1')
for name,fn in [('changed_pitch',lambda m:m.find('note/pitch/step').__setattr__('text','C')),('added_note',lambda m:m.append(copy.deepcopy(m.find('note')))),('changed_written_type',lambda m:m.find('note/type').__setattr__('text','eighth')),('protected_surplus_annotation',added_annotation),('changed_rest_type',lambda m:next(n for n in m.findall('note')if n.find('rest')is not None).find('type').__setattr__('text','quarter'))]:
    tree=ET.parse(candidate);fn(tree.findall('part/measure')[12]);f=OUT/(name+'.musicxml');tree.write(f,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');r=apply(base,f,out);assert not r['changes']and f.read_bytes()==out.read_bytes(),name;ok(name+'_rejects_transaction')
stale=copy.deepcopy(base);stale['proposals'][0]['source_inputs'][0]['sha256']='0'*64
try:apply(stale,candidate,OUT/'stale.musicxml')
except AssertionError:ok('stale_actual_source_rejected')
else:raise AssertionError('Stale source accepted')
# The narrow tie fallback may accept actual bare quarters but must not turn
# any accepted printed source flag in this bar into a quarter.
flagged=[r for r in p['source_rows']if r['value'].get('flag')]
assert len(flagged)>=4
for r in flagged:assert detached_quarter(gray,r['head'],seg['staffs'][r['staff_index']],u)is None,r['ordinal']
ok('all_actual_flagged_notes_reject_bare_quarter_fallback')
result={'passed':len(rows),'total':len(rows),'all_passed':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
