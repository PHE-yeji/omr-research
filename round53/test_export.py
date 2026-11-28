import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round53/export-controls-v1';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round53'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_stem_chord_export import apply
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();base=json.loads((ROOT/'round53/stem-chord-plan-v2.json').read_text());candidate=Path(base['candidate']);records=[]
def record(name,passed):
    records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));assert passed,name
positive=OUT/'positive.musicxml';r=apply(base,candidate,positive);schema().assertValid(etree.parse(str(positive)));record('actual_complete_four_stream_export_schema_and_content_guards',len(r['changes'])==1)
out=OUT/'again.musicxml';r=apply(base,positive,out);record('idempotent_byte_preserving',not r['changes']and out.read_bytes()==positive.read_bytes())
first=lambda p:p['source_rows'][0]
flag=lambda p:next(r for r in p['source_rows']if r['value'].get('flag'))
changed=lambda p:next(r for r in p['source_rows']if r.get('pitch_proof'))
chord=lambda p:next(a for s in p['source_streams']for a in s['attacks']if len(a['heads'])>1)
rest=lambda p:next(a for s in p['source_streams']for a in s['attacks']if a['rest'])
mutations=[('missing_note',lambda p:p['source_rows'].pop()),('duplicate_note_identity',lambda p:p['source_rows'][1].__setitem__('ordinal',first(p)['ordinal'])),('wrong_onset',lambda p:first(p).__setitem__('onset','7')),('wrong_bar_length',lambda p:p.__setitem__('bar_length','3')),('no_completeness_proof',lambda p:p.__setitem__('all_physical_heads_and_stem_chords_complete',False)),('source_meter_conflict',lambda p:p['source_meters'][0].__setitem__('numerator',3)),('unaccepted_source_meter',lambda p:p['source_meters'][0].__setitem__('accepted',False)),('written_duration_conflict',lambda p:first(p).__setitem__('duration','1')),('unaccepted_flag',lambda p:flag(p)['value']['flag'].__setitem__('accepted',False)),('wrong_flag_level',lambda p:flag(p)['value']['flag'].__setitem__('level',2)),('missing_chord_member',lambda p:chord(p)['heads'].pop()),('duplicate_chord_member',lambda p:chord(p)['heads'].append(chord(p)['heads'][0])),('source_chord_stem_conflict',lambda p:next(r for r in p['source_rows']if r['id']==chord(p)['heads'][0])['value']['stem'].__setitem__('x',0)),('missing_source_dot',lambda p:next(r for r in p['source_rows']if r['source_dots'])['source_dots'].clear()),('missing_rest',lambda p:next(s for s in p['source_streams']if any(a['rest']for a in s['attacks']))['attacks'].pop(0)),('wrong_rest_identity',lambda p:rest(p)['binding']['source_model_rest'].__setitem__('duration','2')),('missing_source_pitch_proof',lambda p:changed(p).__setitem__('pitch_proof',None)),('unexcluded_source_accidental',lambda p:changed(p)['pitch_proof']['all_supported_source_signs_excluded'].__setitem__('accepted',False)),('source_key_unaccepted',lambda p:changed(p)['pitch_proof']['source_key'].__setitem__('accepted',False)),('printed_tuplet_veto',lambda p:p['source_full_beam_groups'][0]['digit_candidates'].append({'classification':{'accepted':True,'value':3}}))]
for name,fn in mutations:
    q=copy.deepcopy(base);fn(q['proposals'][0]);out=OUT/(name+'.musicxml');r=apply(q,candidate,out);record(name,not r['changes']and out.read_bytes()==candidate.read_bytes())
q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
try:apply(q,candidate,OUT/'stale.musicxml')
except AssertionError:record('changed_source_hash_refused',True)
else:record('changed_source_hash_refused',False)
for name,mutate in [('current_meter_conflict',lambda t:t.find('part/measure/attributes/time/beats').__setattr__('text','3')),('residual_tie_refused',lambda t:ET.SubElement(read(t.getroot())[changed(base['proposals'][0])['ordinal']]['node'],'tie',type='start'))]:
    tree=ET.parse(candidate);mutate(tree);altered=OUT/(name+'-input.musicxml');tree.write(altered,encoding='utf-8',xml_declaration=True);q=copy.deepcopy(base);q['candidate_sha256']=sha(altered);out=OUT/(name+'.musicxml');r=apply(q,altered,out);record(name,not r['changes']and out.read_bytes()==altered.read_bytes())
# Preserve nontrivial expressions, rest metadata and timed directions during a
# real positive transaction; update candidate identities only for actual inputs.
tree=ET.parse(candidate);nodes=read(tree.getroot());residual=nodes[changed(base['proposals'][0])['ordinal']]['node'];residual.set('test-owner','retained');notation=residual.find('notations')
if notation is None:notation=ET.SubElement(residual,'notations')
ET.SubElement(ET.SubElement(notation,'articulations'),'accent')
rr=tree.findall('part/measure')[1].find("note[rest]");rr.set('print-object','yes');direction=ET.Element('direction',placement='above');ET.SubElement(ET.SubElement(direction,'direction-type'),'words').text='preserve-expression';ET.SubElement(direction,'offset').text='2';ET.SubElement(direction,'staff').text='1';tree.findall('part/measure')[1].insert(2,direction);altered=OUT/'protected-input.musicxml';tree.write(altered,encoding='utf-8',xml_declaration=True);q=copy.deepcopy(base);q['candidate_sha256']=sha(altered);out=OUT/'protected-output.musicxml';r=apply(q,altered,out);record('retained_note_expression_rest_metadata_and_timed_direction',len(r['changes'])==1 and ET.parse(out).find(".//note[@test-owner='retained']/notations/articulations/accent")is not None)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
