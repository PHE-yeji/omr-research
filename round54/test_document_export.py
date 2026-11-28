import copy,json,sys,time,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_document_ties import plan,sha
from source_document_ties_export import apply
from run_checks import schema
from lxml import etree
OUT=ROOT/'round54/export-controls-v3';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round54/document-tie-plan-v4.json').read_text());candidate=Path(base['candidate']);records=[]
def record(name,passed,**extra):
    records.append({'name':name,'passed':bool(passed),**extra});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
positive=OUT/'positive.musicxml';r=apply(base,candidate,positive);schema().assertValid(etree.parse(str(positive)));record('actual_source_replay_export_schema_and_content',len(r['changes'])==1)
out=OUT/'again.musicxml';r=apply(base,positive,out);record('same_plan_idempotent_byte_preserving',not r['changes']and out.read_bytes()==positive.read_bytes())
for name,fn in [('no_stop_arc_proof',lambda p:p['stop']['source_arc'].__setitem__('accepted',False)),('forged_pitch',lambda p:p['stop']['identity'].__setitem__('step','F')),('wrong_ordinal',lambda p:p.__setitem__('stop_ordinal',p['stop_ordinal']+1)),('fabricated_temporal_boolean',lambda p:p.__setitem__('temporal_adjacent_same_staff_voice_pitch',False)),('altered_source_profile',lambda p:p['start']['source_arc']['pixel_profile'][0].__setitem__(1,999)),('unproved_key',lambda p:p['start']['source_key'].__setitem__('fifths',0))]:
    q=copy.deepcopy(base);fn(q['proposals'][0]);out=OUT/(name+'.musicxml');r=apply(q,candidate,out);record(name,not r['changes']and out.read_bytes()==candidate.read_bytes())
q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
try:apply(q,candidate,OUT/'stale.musicxml')
except AssertionError:record('changed_source_hash_refused',True)
else:record('changed_source_hash_refused',False)
for name,mutate in [('page_order_refused',lambda pp:pp.reverse()),('duplicate_page_refused',lambda pp:pp.__setitem__(2,copy.deepcopy(pp[1]))),('missing_page_refused',lambda pp:pp.pop()),('wrong_original_page_identity',lambda pp:pp[2].__setitem__('case',pp[1]['case'])),('assembled_page_candidate_conflict',lambda pp:pp[2].__setitem__('candidate',pp[1]['candidate']))]:
    pp=copy.deepcopy(base['pages']);mutate(pp)
    try:plan(pp,candidate)
    except (AssertionError,KeyError):record(name,True)
    else:record(name,False)
# Mixed original documents must refuse even if both source images are valid.
mixed=copy.deepcopy(base['pages']);other=json.loads((ROOT/'round53/actual-complete-schumann/manifest.json').read_text())['pages'][0];mixed[0]={k:other[k]for k in ['page','case','candidate','xml_boundary_measure_map']}
try:plan(mixed,candidate)
except AssertionError:record('mixed_pdf_documents_refused',True)
else:record('mixed_pdf_documents_refused',False)
# Existing decorations and timed non-note content must survive an actual
# positive edit. Update source/page identity consistently for this test only.
pp=copy.deepcopy(base['pages']);src=Path(pp[2]['candidate']);tree=ET.parse(src);notes=tree.findall('part/measure')[-1].findall('note');owner=next(n for n in notes if n.find("notations/slur[@type='start']")is not None);owner.set('test-protected-owner','yes');ET.SubElement(ET.SubElement(owner.find('notations'),'articulations'),'accent');tree.findall('part/measure')[-1].append(ET.Element('direction',placement='below'));d=tree.findall('part/measure')[-1].findall('direction')[-1];ET.SubElement(ET.SubElement(d,'direction-type'),'words').text='retain expression';altered=OUT/'protected-page3.musicxml';tree.write(altered,encoding='utf-8',xml_declaration=True);pp[2]['candidate']=str(altered);root=ET.parse(pp[0]['candidate']).getroot();root.find('part')[:]=[];i=0
for row in pp:
    for m in ET.parse(row['candidate']).findall('part/measure'):i+=1;n=copy.deepcopy(m);n.set('number',str(i));root.find('part').append(n)
assembled=OUT/'protected-input.musicxml';ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);q=plan(pp,assembled);out=OUT/'protected-output.musicxml';r=apply(q,assembled,out);record('preserve_existing_expression_attributes_and_timed_direction',len(r['changes'])==1 and ET.parse(out).find(".//note[@test-protected-owner='yes']/notations/articulations/accent")is not None)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))


