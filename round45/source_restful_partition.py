"""Enumerate source-note directions and actual-rest roles, never fill missing time."""
import copy,itertools
from fractions import Fraction as F
from source_counterstem_partition import VALUES as NOTE_VALUES
VALUES={**NOTE_VALUES,'128th':F(1,32)}
def enumerate_partitions(source_rows,source_rests,bar_length,unit):
    if len({r['head_id']for r in source_rows})!=len(source_rows)or len(source_rests)>8:return []
    staffs=sorted({r['staff']for r in source_rows})
    if len(staffs)!=2 or any(not r.get('value')or r['value']['type']not in VALUES or r['value']['dots']not in[0,1]for r in source_rows):return []
    if any(not r['proof']['accepted']or r['type']not in VALUES or r['dots']!=0 for r in source_rests):return []
    candidates=[]
    for directions in itertools.product([False,True],repeat=2):
        for rest_roles in itertools.product(*[[0,staffs.index(r['staff'])+1]for r in source_rests]):
            rows=copy.deepcopy(source_rows);rests=copy.deepcopy(source_rests);streams=[[],[],[]]
            for r in rows:
                v=r['value'];si=staffs.index(r['staff']);role=0 if v['up']==directions[si]else si+1;r.update(x=r['head']['center'][0],duration=str(VALUES[v['type']]*(F(3,2)if v['dots']else 1)),role=role);streams[role].append(r)
            for r,role in zip(rests,rest_roles):r.update(role=role,duration=str(VALUES[r['type']]));streams[role].append(r)
            if any(not s for s in streams)or{r['staff']for r in streams[0]if not r.get('rest')}!=set(staffs):continue
            if any(sum((F(r['duration'])for r in s),F(0))!=F(bar_length)for s in streams):continue
            valid=True
            for s in streams:
                s.sort(key=lambda r:r['x']);cursor=F(0)
                if any(b['x']-a['x']<.4*unit for a,b in zip(s,s[1:])):valid=False;break
                for r in s:r['onset']=str(cursor);cursor+=F(r['duration'])
            if not valid:continue
            anchors=[]
            for role,s in enumerate(streams[1:],1):
                for r in s:
                    matches=[q for q in streams[0]if abs(q['x']-r['x'])<.9*unit]
                    if len(matches)!=1 or matches[0]['onset']!=r['onset']:valid=False;break
                    anchors.append({'slow_head':r.get('head_id'),'slow_rest':r.get('source_rest_id'),'fast_head':matches[0].get('head_id'),'fast_rest':matches[0].get('source_rest_id'),'onset':r['onset'],'dx_spaces':abs(r['x']-matches[0]['x'])/unit})
                if not valid:break
            if valid:candidates.append({'fast_directions':dict(zip(staffs,directions)),'streams':streams,'independent_columns':anchors,'bar_length':str(bar_length),'reference_used':False})
    return candidates
