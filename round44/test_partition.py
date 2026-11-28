import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44';sys.path.insert(0,str(OUT))
from source_counterstem_partition import enumerate_partitions
p=json.loads((OUT/'next-source44-physical-inventory.json').read_text());rows=p['source_rows'];u=19.20551819813619;checks=[]
def ok(name):checks.append(name);print(name)
r=enumerate_partitions(rows,'4',u);assert len(r)==1;ok('unique_source_counterstem_partition_with_three_complete_clocks')
a=r[0];assert [len(s)for s in a['streams']]==[16,5,4];ok('counts_observed_after_partition_never_used_to_select')
last=next(q for q in a['streams'][1]if q['head_id']==101);assert last['value']['type']=='16th'and last['onset']=='15/4';ok('slow_final_sixteenth_remains_in_slow_role')
dot=next(q for q in a['streams'][1]if q['head_id']==102);assert dot['duration']=='3/4'and dot['onset']=='3';ok('real_dotted_eighth_establishes_slow_final_attack')
q=copy.deepcopy(rows);next(r for r in q if r['head_id']==102)['value']['dots']=0;assert not enumerate_partitions(q,'4',u);ok('missing_dot_breaks_independent_clock')
q=copy.deepcopy(rows);next(r for r in q if r['head_id']==101)['value']['up']=False;assert not enumerate_partitions(q,'4',u);ok('incorrect_final_stem_direction_cannot_enter_fast_role')
q=copy.deepcopy(rows);q.pop(0);assert not enumerate_partitions(q,'4',u);ok('missing_head_prevents_complete_proposal')
q=copy.deepcopy(rows);q.append(copy.deepcopy(q[0]));assert not enumerate_partitions(q,'4',u);ok('duplicate_head_rejected')
q=copy.deepcopy(rows);next(r for r in q if r['head_id']==129)['head']['center'][0]+=2*u;assert not enumerate_partitions(q,'4',u);ok('incorrect_column_withholds_complete_partition')
q=copy.deepcopy(rows);q.reverse();assert enumerate_partitions(q,'4',u)==r;ok('inventory_order_does_not_change_partition')
(OUT/'counterstem-partition.json').write_text(json.dumps({'partition':a,'passed':len(checks),'checks':checks,'diagnostic_only':True,'candidate_not_modified':True},indent=2))
