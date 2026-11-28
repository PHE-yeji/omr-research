import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45/export-controls';OUT.mkdir(exist_ok=False)
sys.path[:0]=[str(ROOT/'round45'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_rest_export import apply,protected_rest_can_be_omitted
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());records=[]
def ok(name):records.append({'name':name,'passed':True});print(name,flush=True)
for page in [1,2]:
    base=load(ROOT/f'round45/rest-clock-page{page}-v2-plan.json');candidate=Path(base['candidate']);positive=OUT/f'page{page}-positive.musicxml'
    audit=apply(base,candidate,positive);assert len(audit['changes'])==1 and not audit['withheld'];schema().assertValid(etree.parse(str(positive)));ok(f'page{page}_source_complete_positive_schema')
    again=OUT/f'page{page}-again.musicxml';audit=apply(base,positive,again);assert not audit['changes']and again.read_bytes()==positive.read_bytes();ok(f'page{page}_already_applied_byte_preserving')
    reordered=copy.deepcopy(base);reordered['proposals'][0]['source_rows'].reverse();reordered['proposals'][0]['source_rests'].reverse();out=OUT/f'page{page}-reordered.musicxml';audit=apply(reordered,candidate,out);assert audit['changes']and out.read_bytes()==positive.read_bytes();ok(f'page{page}_independent_source_order')
    mutations=[('missing_note',lambda p:p['source_rows'].pop()),('conflicting_clock',lambda p:p['source_rows'][0].__setitem__('onset','17')),('conflicting_meter',lambda p:p.__setitem__('source_bar_length','3'))]
    if page==1:
        mutations.extend([('unproved_absence',lambda p:p['omitted_model_rests'][0]['source_absence'].__setitem__('accepted',False)),('connected_unexplained_ink',lambda p:p['omitted_model_rests'][0]['source_absence'].__setitem__('largest_unexplained_component_pixels',2)),('missing_measured_staff',lambda p:p['omitted_model_rests'][0]['source_absence']['actual_long_staff_stroke_proofs'].pop()),('uncovered_old_rest',lambda p:p['omitted_model_rests'].clear())])
    else:
        mutations.extend([('unproved_actual_rest',lambda p:p['source_rests'][0]['proof'].__setitem__('accepted',False)),('uncertain_dot',lambda p:p['source_rests'][0]['adjacent_dot_candidates'].append([1,2,3,4,5])),('missing_actual_rest',lambda p:p['source_rests'].pop()),('wrong_rest_duration',lambda p:p['source_rests'][0].__setitem__('duration','2')),('wrong_rest_role',lambda p:p['source_rests'][0].__setitem__('role',1))])
    for name,fn in mutations:
        q=copy.deepcopy(base);fn(q['proposals'][0]);out=OUT/f'page{page}-{name}.musicxml';audit=apply(q,candidate,out);assert not audit['changes']and out.read_bytes()==candidate.read_bytes(),name;ok(f'page{page}_{name}_withholds_transaction')
    q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
    try:apply(q,candidate,OUT/f'page{page}-stale-source.musicxml')
    except AssertionError:ok(f'page{page}_changed_source_hash_rejected')
    else:raise AssertionError('Changed source accepted')
for name,xml in [('plain','<note><rest/><duration>1</duration><type>16th</type><staff>1</staff></note>'),('hidden','<note print-object="no"><rest/></note>'),('fermata','<note><rest/><notations><fermata/></notations></note>'),('display_position','<note><rest><display-step>B</display-step><display-octave>4</display-octave></rest></note>'),('whole_measure','<note><rest measure="yes"/></note>'),('cue','<note><rest/><cue/></note>')]:
    assert protected_rest_can_be_omitted(ET.fromstring(xml))==(name=='plain');ok(name+'_rest_protection')
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
