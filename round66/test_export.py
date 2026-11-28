import copy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2

R=Path(__file__).resolve().parents[1];O=R/'round66/pitch-export-controls-v1';O.mkdir(exist_ok=False)
sys.path[:0]=[str(R/'round66'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
import source_complete_retained_pitch as planner
sys.path.insert(0,str(R/'round66'))
import source_complete_retained_export as exporter
from source_temporal_notes import read
from source_document_ties import sha
from source_recovered_chord_export import floating_events,protected
from run_checks import schema
from lxml import etree
assert Path(planner.__file__).resolve().parent==R/'round66' and Path(exporter.__file__).resolve().parent==R/'round66'
load=lambda p:json.loads(Path(p).read_text());manifest=load(R/'round65/actual-complete-satie/manifest.json');row=manifest['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(row['candidate_before_document_context']);original=candidate.read_bytes();args=dict(image=case/'source.png',primary=case/'source.musicxml',tokens=case/'tokens.json',segmentation=stage/'augmented-segmentation.json',beam_graph=stage/'beam-graph.json');p=planner.plan(**args,candidate=candidate);records=[]
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
check('correct_current_prototype_import_paths',Path(planner.__file__).resolve().parent==Path(exporter.__file__).resolve().parent==R/'round66')
check('one_source_complete_final_bar_proposal',[q['measure']for q in p['proposals']]==[2]and all(not q['missing_ids']and not q['removed_duplicate_nodes']for q in p['proposals']))
target=O/'positive.musicxml';z=exporter.apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));check('replanned_source_export_matches_development',target.read_bytes()==(R/'round66/page2-development-v3.musicxml').read_bytes()and len(z['changes'])==1 and not z['withheld'])
aa=read(ET.parse(candidate).getroot());bb=read(ET.parse(target).getroot());corrections={r['ordinal']:r for q in p['proposals']for r in q['source_rows']if r['source_note']is not None};paired=[]
for i,a in enumerate(aa):
 expected=[a[k]for k in ['step','alter','octave']]
 if i in corrections:expected=corrections[i]['new_pitch']
 matches=[b for b in bb if [b[k]for k in ['step','alter','octave']]==expected and all(a[k]==b[k]for k in ['measure','staff','voice','onset','duration'])];assert len(matches)==1;paired.append((a,matches[0]))
check('only_single_existing_pitch_changes',len(aa)==len(bb)and sum([a[k]for k in ['step','alter','octave']]!=[b[k]for k in ['step','alter','octave']]for a,b in paired)==1)
check('all_retained_onsets_durations_staff_and_voices_equal',all(all(a[k]==b[k]for k in ['measure','staff','voice','onset','duration'])for a,b in paired))
check('source_expressions_and_floating_events_preserved',floating_events(ET.parse(candidate).getroot())==floating_events(ET.parse(target).getroot())and all(protected(a['node'],True)==protected(b['node'],True)for a,b in paired))
second=O/'same-plan.musicxml';q=exporter.apply(p,target,second);check('same_plan_idempotent_exact_bytes',second.read_bytes()==target.read_bytes()and not q['changes'])

def forged(name,mutate):
 q=copy.deepcopy(p);mutate(q);path=O/(name+'.musicxml');audit=exporter.apply(q,candidate,path);(O/(name+'.json')).write_text(json.dumps(audit,indent=2));check(name,path.read_bytes()==original and not audit['changes'])
changed=next(i for i,r in enumerate(p['proposals'][0]['source_rows'])if r['source_note']is not None and r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']])
forged('forged_pitch_veto',lambda q:q['proposals'][0]['source_rows'][changed]['new_pitch'].__setitem__(1,99))
forged('forged_geometry_veto',lambda q:q['proposals'][0]['source_rows'][changed]['geometry'].__setitem__('index',0))
forged('forged_explicit_natural_alter_veto',lambda q:q['proposals'][0]['source_rows'][changed]['pitch_proof']['explicit_source_sign'].__setitem__('alter',99))
forged('forged_duplicate_node_veto',lambda q:q['proposals'][0]['removed_duplicate_nodes'].append({'removed_ordinal':15,'retained_ordinal':16}))
forged('forged_natural_symbol_veto',lambda q:q['proposals'][0]['source_rows'][changed]['pitch_proof']['explicit_source_sign']['glyph'].__setitem__('box',[1,2,3,4]))

root=ET.parse(candidate).getroot();n=read(root)[11]['node'];ET.SubElement(n,'tie',type='start');tie=O/'existing-tie.musicxml';ET.ElementTree(root).write(tie,encoding='utf-8',xml_declaration=True);tp=planner.plan(**args,candidate=tie);check('existing_tie_on_corrected_note_veto',not tp['proposals'])

g=cv2.imread(str(case/'source.png'),0);r=p['proposals'][0]['source_rows'][changed];x,y=r['head']['center'];im=g.copy();w,h=r['head']['size'];cv2.rectangle(im,(round(x-w/2-1),round(y-h/2-1)),(round(x+w/2+1),round(y+h/2+1)),255,-1);image=O/'erased-real-head.png';cv2.imwrite(str(image),im);mutated={**args,'image':image};mp=planner.plan(**mutated,candidate=candidate);check('erased_real_head_stops_pitch_correction',not mp['proposals'])
check('original_candidate_bytes_preserved',candidate.read_bytes()==original)
im=g.copy();sign=p['proposals'][0]['source_rows'][changed]['pitch_proof']['explicit_source_sign']['glyph'];x,y,w,h=sign['box'];im[y:y+h,x:x+w]=255;image=O/'erased-required-natural.png';cv2.imwrite(str(image),im);np=planner.plan(**{**args,'image':image},candidate=candidate);check('erased_required_natural_never_forces_old_natural',not np['proposals'])
stored=json.loads(json.dumps(p));target=O/'persisted-plan.musicxml';audit=exporter.apply(stored,candidate,target);check('persisted_plan_replays_exact_source',target.read_bytes()==(R/'round66/page2-development-v3.musicxml').read_bytes()and len(audit['changes'])==1)

(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
