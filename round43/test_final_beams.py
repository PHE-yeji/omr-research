import collections,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round43/voice-final';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_paired_export import source_beam_marks,apply
from source_temporal_notes import read
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/'round42/plan.json');p=base['proposals'][0];checks=[]
def ok(name):checks.append(name);print(name,flush=True)
m=source_beam_marks(p)
for ids in [[202,204,205],[208,209,210]]:
    for level in [1,2]:assert [m[i][level]for i in ids]==['begin','continue','end']
ok('actual_overlapping_pairs_form_two_three_note_groups_at_both_levels')
for ids in [[193,194],[195,196],[197,198],[199,200]]:
    for level in [1,2]:assert [m[i][level]for i in ids]==['begin','end']
ok('separate_actual_source_pairs_remain_separate')
assert 203 not in m and 206 not in m;ok('source_unconnected_singletons_receive_no_invented_beam')
q=copy.deepcopy(p);q['source_rails'].reverse();assert dict(source_beam_marks(q))==dict(m);ok('edge_iteration_order_cannot_change_marks')
q=copy.deepcopy(p);q['source_rails']+=copy.deepcopy(q['source_rails']);assert dict(source_beam_marks(q))==dict(m);ok('duplicate_proof_edges_are_idempotent')
def row(i,x,level=2,role=0,staff='1',up=False):return {'ordinal':i,'x':x,'onset':str(F(x,4)),'duration':'1/4','role':role,'staff':staff,'value':{'up':up,'beam_level':level}}
def rail(a,b,count=2):return {'ordinals':[a,b],'stack':{'count':count}}
q={'source_rows':[row(i,i)for i in range(4)],'source_rails':[rail(0,1),rail(2,3)]};b=source_beam_marks(q);assert [b[i][1]for i in range(4)]==['begin','end','begin','end'];ok('adjacent_unconnected_groups_are_never_joined')
q={'source_rows':[row(0,0,1),row(1,1),row(2,2)],'source_rails':[rail(0,1,1),rail(1,2,2)]};b=source_beam_marks(q);assert [b[i][1]for i in range(3)]==['begin','continue','end'] and 2 not in b[0]and [b[i][2]for i in [1,2]]==['begin','end'];ok('mixed_beam_levels_have_independent_connected_groups')
for field,val in [('role',1),('staff','2'),('up',True),('beam_level',1),('onset','3'),('ordinal',0)]:
    q={'source_rows':[row(0,0),row(1,1)],'source_rails':[rail(0,1)]};r=q['source_rows'][1];(r['value']if field in ['up','beam_level']else r)[field]=val
    try:source_beam_marks(q)
    except ValueError:ok('reject_conflicting_'+field)
    else:raise AssertionError(field)
q={'source_rows':[row(i,i)for i in range(3)],'source_rails':[rail(0,2)]}
try:source_beam_marks(q)
except ValueError:ok('reject_beam_over_unproved_temporal_gap')
else:raise AssertionError('gap')
candidate=Path(load(ROOT/'round41/entrypoint-final/manifest.json')['pages'][2]['candidate']);target=OUT/'page03-development.musicxml';result=apply(base,candidate,target);assert len(result['changes'])==1;schema().assertValid(etree.parse(str(target)))
old=Path(load(ROOT/'round42/entrypoint-final/manifest.json')['pages'][2]['candidate']);assert collections.Counter(tuple(sorted(e.items()))for e in analyze(old)[1])==collections.Counter(tuple(sorted(e.items()))for e in analyze(target)[1]);ok('actual_all_note_and_rest_fields_unchanged')
a=ET.parse(old).getroot();b=ET.parse(target).getroot()
for root in [a,b]:
    for n in root.findall('part/measure/note'):
        for beam in n.findall('beam'):n.remove(beam)
def semantic_note(n):
    n=copy.deepcopy(n)
    for e in n.iter():
        if e.text is not None and not e.text.strip():e.text=None
        if e.tail is not None and not e.tail.strip():e.tail=None
    return ET.tostring(n)
assert all(collections.Counter(semantic_note(n)for n in x.findall('note'))==collections.Counter(semantic_note(n)for n in y.findall('note'))for x,y in zip(a.findall('part/measure'),b.findall('part/measure')));ok('all_note_content_except_beams_preserved_under_serialization')
notes=[n for n in read(ET.parse(target).getroot())if n['measure']==9];opened=set();errors=[]
for n in sorted(notes,key=lambda n:(F(n['onset']),n['voice'])):
    for beam in n['node'].findall('beam'):
        key=(n['voice'],n['staff'],beam.get('number','1'));text=beam.text
        if text=='begin':assert key not in opened;opened.add(key)
        elif text=='continue':assert key in opened
        elif text=='end':assert key in opened;opened.remove(key)
        else:raise AssertionError(text)
assert not opened;ok('actual_chronological_beam_state_sequence_valid')
q=copy.deepcopy(base);bad=q['proposals'][0];bad['source_rows'][0]['role']=99
# Force a real connected edge into conflicting lanes; reject whole transaction.
i=bad['source_rails'][0]['ordinals'][0];next(r for r in bad['source_rows']if r['ordinal']==i)['role']=99
out=OUT/'invalid-beam-transaction.musicxml';r=apply(q,candidate,out);assert not r['changes']and out.read_bytes()==candidate.read_bytes();ok('invalid_beam_evidence_withholds_entire_transaction')
(OUT/'beam-controls.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'all_passed':True,'note_fields_unchanged':True,'reference_used_for_repair':False,'source_groups':{str(i):dict(v)for i,v in m.items()}},indent=2))
print(json.dumps({'passed':len(checks),'all_passed':True}))
