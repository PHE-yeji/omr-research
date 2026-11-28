"""Enumerate complete source attacks into lanes without consulting model time."""
import copy,itertools
from fractions import Fraction as F
def partition(attacks,bar_length,unit,max_lanes=4):
    if not attacks or len(attacks)>18:return []
    total=sum((F(a['duration'])for a in attacks),F(0));length=F(bar_length)
    if length<=0 or total/length!=(total/length).__floor__():return []
    lanes=int(total/length)
    if not 1<=lanes<=max_lanes:return []
    ordered=sorted(copy.deepcopy(attacks),key=lambda a:(a['x'],a['id']));solutions=[]
    def visit(i,streams,sums):
        if len(solutions)>1:return
        if i==len(ordered):
            if len(streams)!=lanes or any(s!=length for s in sums):return
            out=[]
            for stream in streams:
                cursor=F(0);rr=[]
                for a in stream:
                    q=copy.deepcopy(a);q['onset']=str(cursor);rr.append(q);cursor+=F(q['duration'])
                out.append(rr)
            # A physical x column must imply the same source onset in every
            # lane; independent stems at an equal x cannot happen sequentially.
            for a,b in itertools.combinations([a for s in out for a in s],2):
                if abs(a['column_x']-b['column_x'])<.45*unit and a['onset']!=b['onset']:return
            solutions.append(out);return
        a=ordered[i];duration=F(a['duration'])
        for j,s in enumerate(streams):
            if sums[j]+duration>length or a['column_x']-s[-1]['column_x']<.5*unit:continue
            s.append(a);sums[j]+=duration;visit(i+1,streams,sums);sums[j]-=duration;s.pop()
        if len(streams)<lanes:
            streams.append([a]);sums.append(duration);visit(i+1,streams,sums);sums.pop();streams.pop()
    visit(0,[],[]);return solutions
