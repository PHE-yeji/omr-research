"""Source clock ambiguity and anchor counterexamples, not accuracy claims."""
import copy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round61'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_joint_clock_projection import derive,partitions,choose_voices
from source_joint_staff_clock import grace_anchor
O=R/'round61/projection-controls-v3';O.mkdir(exist_ok=False);records=[]
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});print(records[-1],flush=True);assert ok,name
p=json.loads((R/'round61/page1-joint-plan-v2.json').read_text())['proposals'][0];u=p['unit'];c=next(c for c in json.loads((R/'round60/page1-inventory-v3.json').read_text())['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==1439)
z=derive(c,u);check('different_partitions_one_complete_event_clock',z['accepted']and len(z['solutions'])>=2 and z['distinct_clock_projections']==1 and z['all_solutions_enumerated_without_truncation'])
check('clock_proof_survives_persisted_json_replay',json.loads(json.dumps(z))==z)
permuted=copy.deepcopy(c);permuted['attacks'].reverse();check('source_attack_input_order_independent',derive(permuted,u)==z)
shift=copy.deepcopy(c)
for a in shift['attacks']:a['column_x']+=1000;a['x']+=1000
zz=derive(shift,u);check('horizontal_translation_same_note_clocks',zz['accepted']and {(h,t,d)for s in zz['solutions']for h,t,d in s['clock_projection']if not h.startswith('rest:')}=={(h,t,d)for s in z['solutions']for h,t,d in s['clock_projection']if not h.startswith('rest:')})
for a in c['attacks']:a['onset']='999';a['voice']='bogus'
zm=derive(c,u);check('decoder_onset_voice_never_schedule',zm['accepted']and [q['clock_projection']for q in zm['solutions']]==[q['clock_projection']for q in z['solutions']])
attacks=[{'id':i,'column_x':i*10,'duration':'1','heads':[str(i)],'staff':'1','rest':False}for i in range(19)]
check('bounded_solver_refuses_more_than18_attacks',partitions(attacks,'19',1)==([],False))
aa=[{'id':i,'column_x':i*10,'duration':'1','heads':[str(i)],'staff':'1','rest':False}for i in range(6)]
ps,overflow=partitions(aa,'3',1,limit=1);check('partition_limit_marks_truncation',overflow)
bad=copy.deepcopy(c);bad['source_rails'].append({'source_role_ids':['h216','h203']});check('beam_cannot_join_simultaneous_distinct_streams',not derive(bad,u)['accepted'])
bad=copy.deepcopy(c);bad['source_rails'].append({'source_role_ids':['h180-filled','h182']});check('beam_cannot_skip_intervening_actual_attacks',not derive(bad,u)['accepted'])
bad=copy.deepcopy(c)
for a in bad['attacks']:
 if a['heads']==['h180-half']:a['column_x']+=2*u
check('all_streams_must_start_at_first_source_column',not derive(bad,u)['accepted'])
# Deliberately no column/beam evidence for several complete assignments.
amb={'attacks':[], 'source_rails':[]}
for staff in ['1','2']:
 for j,(x,d)in enumerate([(0,'1'),(.1,'1'),(3,'1'),(6,'1'),(9,'1'),(12,'1')]):
  amb['attacks'].append({'id':len(amb['attacks']),'staff':staff,'column_x':x,'duration':d,'heads':[f'{staff}-{j}'],'rest':False})
za=derive(amb,1);check('multiple_event_projections_refuse',not za['accepted']and za['distinct_clock_projections']>1)
gr=p['source_graces'][0];rows=p['source_rows'];anchor=grace_anchor(gr,rows,u);check('actual_reduced_grace_unique_principal',anchor['anchor_ordinal']==116 and anchor['onset']=='2'and anchor['voice']=='1')
for name,modify in [
 ('wrong_grace_pitch',lambda g,rr:g['source_note'].__setitem__('step','D')),
 ('different_accidental_not_same_pitch',lambda g,rr:g['source_note'].__setitem__('alter',1)),
 ('opposite_actual_stem',lambda g,rr:g['source_grace_proof']['source_flag']['proof']['source_stem'].__setitem__('direction','down')),
 ('shifted_grace_beyond_principal',lambda g,rr:g['head']['center'].__setitem__(0,2000)),
 ('multiple_same_pitch_principals',lambda g,rr:rr.append(copy.deepcopy(next(r for r in rr if r['ordinal']==116))))]:
 g,rr=copy.deepcopy(gr),copy.deepcopy(rows);modify(g,rr);check(name,grace_anchor(g,rr,u)is None)
simple=[{'streams':[[{'staff':'1','heads':['a'],'rest':False}],[{'staff':'1','heads':['b'],'rest':False}]]}]
rr=[{'id':'a','staff':'1','source_note':{'voice':'1'}},{'id':'b','staff':'1','source_note':{'voice':'2'}}]
check('unique_voice_label_minimum_accepted',choose_voices(simple,rr,{})is not None)
extra={'id':'c','staff':'1','source_note':{'voice':'2'}};rr=[{'id':'a','staff':'1','source_note':{'voice':'1'}},{'id':'b','staff':'1','source_note':{'voice':'1'}},extra]
check('equal_cost_voice_label_assignment_refused',choose_voices(simple,rr,{})is None)
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
