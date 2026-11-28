"""A source-complete staff can anchor one partial stream on the other staff.

The initial silence is fixed by actual simultaneous printed columns, never
by model onsets or a desired meter. No printed rest is added or removed.
"""
import copy,itertools
from fractions import Fraction as F
from source_joint_clock_projection import derive as complete,partitions

def derive(c,u):
 full=complete(c,u)
 if full['accepted']:return {**full,'partial_staff_anchored':False}
 if not full['all_solutions_enumerated_without_truncation']:return full
 lookup={r['id']:r for r in c['rows']};solutions=[];overflow=False
 for anchor_staff in ['1','2']:
  partial_staff='2'if anchor_staff=='1'else'1';aa=[a for a in c['attacks']if a['staff']==anchor_staff];bb=sorted([copy.deepcopy(a)for a in c['attacks']if a['staff']==partial_staff],key=lambda a:(a['column_x'],a['id']))
  if not aa or not bb or len(bb)>18 or any(b['column_x']-a['column_x']<.5*u for a,b in zip(bb,bb[1:])):continue
  directions={lookup[h]['value']['stem']['direction']for a in bb for h in a['heads']if lookup[h]['value']['stem']is not None}
  if len(directions)!=1 or any(lookup[h]['value']['stem']is None for a in bb for h in a['heads']):continue
  total=sum((F(a['duration'])for a in aa),F(0));partial_total=sum((F(a['duration'])for a in bb),F(0))
  for lanes in range(1,5):
   length=total/lanes
   if partial_total>=length:continue
   pp,exceeded=partitions(aa,length,u);overflow|=exceeded
   for ss in pp:
    anchor=[a for s in ss for a in s];first=min(a['column_x']for a in c['attacks'])
    if any(abs(s[0]['column_x']-first)>.65*u for s in ss):continue
    options=[];cursor=F(0)
    for a in bb:
     same=[b for b in anchor if abs(a['column_x']-b['column_x'])<.65*u]
     if same:options.extend(F(b['onset'])-cursor for b in same)
     cursor+=F(a['duration'])
    if not options or len(set(options))!=1:continue
    shift=options[0]
    if shift<0 or shift+partial_total>length:continue
    partial=copy.deepcopy(bb);cursor=shift
    for a in partial:a['onset']=str(cursor);cursor+=F(a['duration'])
    streams=copy.deepcopy(ss)+[partial];flat=[a for s in streams for a in s]
    if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a,b in itertools.combinations(flat,2)):continue
    owners={h:(j,i)for j,s in enumerate(streams)for i,a in enumerate(s)for h in a['heads']};valid=True
    for rail in c['source_rails']:
     pos=[owners[h]for h in rail['source_role_ids']]
     if len({j for j,i in pos})!=1 or sorted(i for j,i in pos)!=list(range(min(i for j,i in pos),max(i for j,i in pos)+1)):valid=False;break
    if not valid:continue
    clock=sorted([[h,a['onset'],a['duration']]for a in flat for h in a['heads']]+[[f'rest:{a["staff"]}:{a["column_x"]}',a['onset'],a['duration']]for a in flat if a['rest']]);solutions.append({'length':str(length),'streams':streams,'clock_projection':clock,'complete_anchor_staff':anchor_staff,'source_column_anchored_partial_staff':partial_staff,'initial_unprinted_silence':str(shift),'no_rest_glyph_invented':True})
 projections={(s['length'],tuple(tuple(v)for v in s['clock_projection']))for s in solutions}
 return {'accepted':not overflow and len(projections)==1,'solutions':solutions,'distinct_clock_projections':len(projections),'all_solutions_enumerated_without_truncation':not overflow,'reference_or_xml_meter_used_to_schedule':False,'partial_staff_anchored':True}
