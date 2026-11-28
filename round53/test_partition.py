import copy,json,sys
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round53'))
from source_chord_partition import partition
p=json.loads((ROOT/'round53/stem-chord-plan-v2.json').read_text())['proposals'][0];records=[]
def run(name,attacks,length,expected):
    before=copy.deepcopy(attacks);solutions=partition(attacks,length,p['unit']);passed=len(solutions)==expected and attacks==before;records.append({'name':name,'passed':passed,'solutions':len(solutions)});assert passed,name
upper=[a for s in p['source_streams']if s['staff']=='1'for a in s['attacks']];lower=[a for s in p['source_streams']if s['staff']=='2'for a in s['attacks']]
run('actual_upper_two_complete_lanes',upper,4,1);run('actual_lower_whole_plus_quarter_chord',lower,4,1)
for i,a in enumerate(upper):run('missing_upper_attack_'+str(i),[b for j,b in enumerate(upper)if i!=j],4,0)
for i,a in enumerate(lower):run('missing_lower_attack_'+str(i),[b for j,b in enumerate(lower)if i!=j],4,1 if F(a['duration'])==4 else 0)
run('wrong_printed_bar_length',upper,3,0)
def attack(i,x,d):return {'id':i,'x':x,'column_x':x,'duration':str(d)}
# Multiple equally complete partitions cannot become one selected clock.
run('two_ambiguous_source_partitions',[attack(0,0,1),attack(1,50,1),attack(2,100,3),attack(3,150,3)],4,2)
run('conflicting_simultaneous_columns',[attack(0,0,2),attack(1,0,2)],4,0)
run('single_complete_lane',[attack(0,0,2),attack(1,50,2)],4,1)
run('no_invented_fillers',[attack(0,0,3)],4,0)
out=ROOT/'round53/partition-controls-v2.json';assert not out.exists();out.write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))

