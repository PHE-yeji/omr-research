import copy,json,sys,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44/export-controls';OUT=ROOT/'round44/export-controls-v2';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_counterstem_export import apply
from source_temporal_notes import read,clef_events
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/'round44/counterstem-plan-v3.json');p=base['proposals'][0];candidate=Path(base['candidate']);positive=OUT/'positive.musicxml';r=apply(base,candidate,positive);checks=[]
def ok(name):checks.append({'name':name,'passed':True});print(name,flush=True)
assert len(r['changes'])==1 and not r['withheld'];schema().assertValid(etree.parse(str(positive)));ok('actual_positive_schema_and_complete_transaction')
assert positive.read_bytes()==(ROOT/'round44/page03-development-initial.musicxml').read_bytes();ok('guarded_export_exactly_equals_independently_evaluated_50bar_candidate')
a=ET.parse(candidate).getroot();b=ET.parse(positive).getroot();assert all(ET.tostring(x)==ET.tostring(y)for i,(x,y)in enumerate(zip(a.findall('part/measure'),b.findall('part/measure')),1)if i!=11);ok('other14_actual_samepage_measures_XML_byte_equal')
notes=[n for n in read(b)if n['measure']==11];assert len(notes)==25 and not b.findall('part/measure')[10].findall('note/rest');ok('all25_pitched_notes_retained_no_rests_added_or_removed')
oldclefs=clef_events(a);newclefs=clef_events(b);assert oldclefs[(1,11)][0]['onset']=='7/4'and newclefs[(1,11)][0]['onset']=='2';assert all(oldclefs[k]==newclefs[k]for k in oldclefs if k!=(1,11));ok('actual_G2_clef_corrected_from_7quarters_to_two_beats_by_source_columns')
assert any(n['node'].findtext('beam[@number="2"]')=='backward hook'for n in notes);ok('actual_short_secondary_hook_serialized')
again=OUT/'again.musicxml';r=apply(base,positive,again);assert not r['changes']and positive.read_bytes()==again.read_bytes();ok('idempotent_second_application_preserves_bytes')
reorder=copy.deepcopy(base);reorder['proposals'][0]['source_rows'].reverse();out=OUT/'reordered-proof.musicxml';r=apply(reorder,candidate,out);assert r['changes']and out.read_bytes()==positive.read_bytes();ok('source_inventory_order_does_not_change_output')
changed=next(r for r in p['source_rows']if r.get('pitch_proof')and r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]);carried=next(r for r in p['source_rows']if len(r.get('pitch_proof',{}).get('same_staff_octave_carry_history',[]))>1)
mutations=[]
def bad_pitch(proposal):next(r for r in proposal['source_rows']if r['ordinal']==changed['ordinal'])['new_pitch'][1]=0 if changed['new_pitch'][1]else 1
def no_proof(proposal):next(r for r in proposal['source_rows']if r['ordinal']==changed['ordinal']).pop('pitch_proof')
def omit_carry(proposal):next(r for r in proposal['source_rows']if r['ordinal']==carried['ordinal'])['pitch_proof']['same_staff_octave_carry_history'].pop(0)
def erase_absence(proposal):next(r for r in proposal['source_rows']if r['ordinal']==carried['ordinal'])['pitch_proof']['same_staff_octave_carry_history'][0]['excluded_all_supported_source_signs']['accepted']=False
mutations=[('unproved_pitch_alter',bad_pitch),('missing_pitch_proof',no_proof),('missing_earlier_carry_head',omit_carry),('unaccepted_sign_exclusion',erase_absence),('missing_secondary_hook',lambda p:p['source_hooks'].clear()),('opposite_hook_direction',lambda p:p['source_hooks'][0]['proof'].__setitem__('mark','forward hook')),('missing_midbar_clef',lambda p:p['source_clef_events'].clear()),('conflicting_bar_length',lambda p:p.__setitem__('source_bar_length','3')),('duplicate_physical_head',lambda p:p['source_rows'][1].__setitem__('head_id',p['source_rows'][0]['head_id'])),('conflicting_role_clock',lambda p:p['source_rows'][0].__setitem__('role',2))]
for name,fn in mutations:
 q=copy.deepcopy(base);fn(q['proposals'][0]);out=OUT/(name+'.musicxml');r=apply(q,candidate,out);assert not r['changes']and out.read_bytes()==candidate.read_bytes(),name;ok(name+'_withholds_entire_transaction')
q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
try:apply(q,candidate,OUT/'stale.musicxml')
except AssertionError:ok('stale_source_hash_rejected')
else:raise AssertionError('stale accepted')
q=ET.parse(candidate);ET.SubElement(q.findall('part/measure')[10],'direction');path=OUT/'changed-candidate.musicxml';q.write(path,encoding='utf-8',xml_declaration=True);out=OUT/'changed-candidate-out.musicxml';r=apply(base,path,out);assert not r['changes']and out.read_bytes()==path.read_bytes();ok('candidate_context_change_rejected')
(OUT/'results.json').write_text(json.dumps({'passed':len(checks),'total':len(checks),'all_passed':True,'checks':checks},indent=2));print(json.dumps({'passed':len(checks),'all_passed':True}))
