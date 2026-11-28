import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_missing_body_export import apply
from source_missing_body import plan,sha
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
OUT=ROOT/'round55/export-controls-v3';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round55/page2-missing-plan-v6.json').read_text());candidate=Path(base['candidate']);records=[]
def record(name,passed):records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
out=OUT/'positive.musicxml';r=apply(base,candidate,out);schema().assertValid(etree.parse(str(out)));record('source_positive_schema_and_existing_content_guards',len(r['changes'])==1)
again=OUT/'again.musicxml';r=apply(base,out,again);record('same_plan_idempotent_bytes',not r['changes']and again.read_bytes()==out.read_bytes())
missing=lambda p:next(r for r in p['source_rows']if r['id']in p['missing_ids'])
for name,fn in [('wrong_new_pitch',lambda p:missing(p).__setitem__('step','G')),('wrong_onset',lambda p:missing(p).__setitem__('onset','1/4')),('wrong_duration',lambda p:missing(p).__setitem__('duration','2')),('no_whole_partner',lambda p:missing(p).__setitem__('owned_whole_partner','invented')),('missing_actual_stem',lambda p:missing(p)['value'].__setitem__('stem',None)),('unaccepted_source_sign_exclusion',lambda p:missing(p)['pitch_proof']['all_supported_source_signs_excluded'].__setitem__('accepted',False)),('missing_source_head',lambda p:p['source_rows'].pop()),('forged_complete_length',lambda p:p['source_complete_length_proof'].__setitem__('tested_lengths',[]))]:
    q=copy.deepcopy(base);fn(q['proposals'][0]);out=OUT/(name+'.musicxml');r=apply(q,candidate,out);record(name,not r['changes']and out.read_bytes()==candidate.read_bytes())
q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
try:apply(q,candidate,OUT/'changed-source.musicxml')
except AssertionError:record('source_hash_changed_refused',True)
else:record('source_hash_changed_refused',False)
args={k:Path(v)for k,v in base['inference_inputs'].items()}
def add_neighbor_tie(tree):
    n=next(n['node']for n in read(tree.getroot())if n['measure']==1 and n['staff']=='2'and n['voice']=='5');n.find('pitch/step').text='F';n.find('pitch/octave').text='2';ET.SubElement(n,'tie',type='start')
for name,mutate in [('wrong_existing_meter',lambda t:t.find('part/measure/attributes/time/beats').__setattr__('text','3')),('existing_note_clock_changed',lambda t:next(n['node']for n in read(t.getroot())if n['measure']==2 and n['voice']=='1'and n['onset']=='0').find('duration').__setattr__('text','2')),('new_pitch_tie_ambiguity',add_neighbor_tie),('gap_metadata_requires_protection',lambda t:t.findall('part/measure')[1].find("forward[voice='5']").set('test-metadata','preserve'))]:
    t=ET.parse(candidate)
    try:mutate(t)
    except StopIteration:
        # A same-pitch sounding tie in the following measure is also unsafe.
        n=next(n['node']for n in read(t.getroot())if n['measure']==3 and n['staff']=='2'and n['voice']=='5'and n['step']=='F'and n['octave']==2);ET.SubElement(n,'tie',type='stop')
    path=OUT/(name+'-input.musicxml');t.write(path,encoding='utf-8',xml_declaration=True);q=plan(**args,candidate=path);out=OUT/(name+'.musicxml');r=apply(q,path,out);record(name,not r['changes']and out.read_bytes()==path.read_bytes())
# A nonempty existing rest cannot be silently consumed as a gap.
t=ET.parse(candidate);m=t.findall('part/measure')[1];forward=m.find("forward[voice='5']");n=ET.Element('note');ET.SubElement(n,'rest');ET.SubElement(n,'duration').text=forward.findtext('duration');ET.SubElement(n,'voice').text='5';ET.SubElement(n,'type').text='quarter';ET.SubElement(n,'staff').text='2';m[list(m).index(forward)]=n;path=OUT/'actual-rest-in-gap-input.musicxml';t.write(path,encoding='utf-8',xml_declaration=True);q=plan(**args,candidate=path);out=OUT/'actual-rest-in-gap.musicxml';r=apply(q,path,out);record('existing_actual_rest_not_overwritten',not r['changes']and out.read_bytes()==path.read_bytes())
t=ET.parse(candidate);node=read(t.getroot())[12]['node'];node.set('test-owner','keep');notation=node.find('notations')
if notation is None:notation=ET.SubElement(node,'notations')
ET.SubElement(ET.SubElement(notation,'articulations'),'accent');path=OUT/'protected-input.musicxml';t.write(path,encoding='utf-8',xml_declaration=True);q=plan(**args,candidate=path);out=OUT/'protected-output.musicxml';r=apply(q,path,out);record('existing_expression_attributes_preserved',len(r['changes'])==1 and ET.parse(out).find(".//note[@test-owner='keep']/notations/articulations/accent")is not None)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))

