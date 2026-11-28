"""Source-only joint clock ambiguity; reference not imported."""
import copy,itertools,json,sys
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_chord_partition import partition
OUT=ROOT/'round61';OUT.mkdir(exist_ok=True)
data=json.loads((ROOT/'round60/page1-inventory-v3.json').read_text());c=next(c for c in data['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==1439);u=19.205557600294412
totals={s:sum((F(a['duration'])for a in c['attacks']if a['staff']==s),F(0))for s in['1','2']};lengths={totals['1']/n for n in range(1,5)}&{totals['2']/n for n in range(1,5)};solutions=[]
for length in sorted(lengths):
 ps={s:partition([a for a in c['attacks']if a['staff']==s],length,u)for s in['1','2']}
 for aa,bb in itertools.product(ps['1'],ps['2']):
  streams=aa+bb;flat=[a for s in streams for a in s]
  if any(abs(s[0]['column_x']-min(a['column_x']for a in flat))>.65*u for s in streams):continue
  if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a in flat for b in flat):continue
  owners={h:(j,i)for j,s in enumerate(streams)for i,a in enumerate(s)for h in a['heads']};valid=True
  for rail in c['source_rails']:
   positions=[owners[h]for h in rail['source_role_ids']]
   if len({j for j,i in positions})!=1 or sorted(i for j,i in positions)!=list(range(min(i for j,i in positions),max(i for j,i in positions)+1)):valid=False
  if valid:solutions.append({'length':str(length),'streams':streams,'clock':sorted([(h,a['onset'],a['duration'])for a in flat for h in a['heads']]+[(f'rest-{a["staff"]}-{a["column_x"]}',a['onset'],a['duration'])for a in flat if a['rest']])})
projections={tuple(tuple(v)for v in s['clock'])for s in solutions};result={'source_totals':{s:str(v)for s,v in totals.items()},'source_partition_solutions':solutions,'distinct_clock_projections':len(projections),'reference_used':False,'inference_not_modified':True}
(OUT/'joint-clock-diagnosis.json').write_text(json.dumps(result,indent=2));print({'partitions':len(solutions),'distinct_clock_projections':len(projections),'lengths':sorted({s['length']for s in solutions})})
