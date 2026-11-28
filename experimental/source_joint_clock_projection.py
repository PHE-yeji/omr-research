"""Derive one event clock shared by all complete two-staff partitions.

Voice labels never decide onset or duration. After all physical partitions
agree on each event clock, labels may preserve existing notation if their
assignment has one unique minimum number of transfers.
"""
import copy,itertools,json
from fractions import Fraction as F

def partitions(attacks,length,u,limit=128):
    total=sum((F(a['duration'])for a in attacks),F(0));length=F(length)
    if not attacks or length<=0 or total/length!=int(total/length):return [],False
    count=int(total/length)
    if not 1<=count<=4 or len(attacks)>18:return [],False
    ordered=sorted(copy.deepcopy(attacks),key=lambda a:(a['column_x'],a['id']));result=[];overflow=False
    def visit(i,streams,sums):
        nonlocal overflow
        if len(result)>=limit:overflow=True;return
        if i==len(ordered):
            if len(streams)!=count or any(s!=length for s in sums):return
            out=[]
            for stream in streams:
                cursor=F(0);rr=[]
                for a in stream:rr.append({**a,'onset':str(cursor)});cursor+=F(a['duration'])
                out.append(rr)
            flat=[a for s in out for a in s]
            if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a,b in itertools.combinations(flat,2)):return
            result.append(out);return
        a=ordered[i];duration=F(a['duration'])
        for j,s in enumerate(streams):
            if sums[j]+duration>length or a['column_x']-s[-1]['column_x']<.5*u:continue
            s.append(a);sums[j]+=duration;visit(i+1,streams,sums);sums[j]-=duration;s.pop()
        if len(streams)<count:
            streams.append([a]);sums.append(duration);visit(i+1,streams,sums);sums.pop();streams.pop()
    visit(0,[],[]);return result,overflow

def derive(c,u):
    totals={s:sum((F(a['duration'])for a in c['attacks']if a['staff']==s),F(0))for s in['1','2']};lengths={totals['1']/n for n in range(1,5)}&{totals['2']/n for n in range(1,5)};solutions=[];tested=[];overflow=False
    for length in sorted(lengths):
        bystaff={}
        for staff in['1','2']:
            bystaff[staff],exceeded=partitions([a for a in c['attacks']if a['staff']==staff],length,u)
            overflow=overflow or exceeded
        tested.append({'length':str(length),'partition_counts':{s:len(q)for s,q in bystaff.items()}})
        if len(bystaff['1'])*len(bystaff['2'])>4096:overflow=True;continue
        for aa,bb in itertools.product(bystaff['1'],bystaff['2']):
            streams=aa+bb;flat=[a for stream in streams for a in stream];first=min(a['column_x']for a in flat)
            if any(abs(s[0]['column_x']-first)>.65*u for s in streams):continue
            if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a,b in itertools.combinations(flat,2)):continue
            owners={h:(j,i)for j,s in enumerate(streams)for i,a in enumerate(s)for h in a['heads']};valid=True
            for rail in c['source_rails']:
                pos=[owners[h]for h in rail['source_role_ids']]
                if len({j for j,i in pos})!=1 or sorted(i for j,i in pos)!=list(range(min(i for j,i in pos),max(i for j,i in pos)+1)):valid=False;break
            if not valid:continue
            clock=sorted([[h,a['onset'],a['duration']]for a in flat for h in a['heads']]+[[f'rest:{a["staff"]}:{a["column_x"]}',a['onset'],a['duration']]for a in flat if a['rest']])
            solutions.append({'length':str(length),'streams':streams,'clock_projection':clock})
    projections={(s['length'],tuple(tuple(v)for v in s['clock_projection']))for s in solutions}
    return {'accepted':not overflow and len(projections)==1,'all_solutions_enumerated_without_truncation':not overflow,'source_written_totals':{s:str(v)for s,v in totals.items()},'tested_lengths':tested,'solutions':solutions,'distinct_clock_projections':len(projections),'reference_or_xml_meter_used_to_schedule':False}

def assign_voices(solution,rows,restbindings):
    lookup={r['id']:r for r in rows};options=[]
    for stream in solution['streams']:
        staff=stream[0]['staff'];voices=sorted({r['source_note']['voice']for r in rows if r['staff']==staff});options.append(voices)
    ranked=[]
    for labels in itertools.product(*options):
        if len(labels)!=len(set(labels)):continue
        cost=0;streams=[]
        for stream,voice in zip(solution['streams'],labels):
            attacks=[]
            for a in stream:
                a=copy.deepcopy(a);a['voice']=voice
                for h in a['heads']:cost+=lookup[h]['source_note']['voice']!=voice
                if a['rest']:
                    b=restbindings.get(tuple(a['proof']['proof']['box']))
                    if b is None:return []
                    a['binding']=b;cost+=b['source_model_rest']['voice']!=voice
                attacks.append(a)
            streams.append({'voice':voice,'staff':stream[0]['staff'],'attacks':attacks})
        ranked.append({'label_transfer_count':cost,'streams':streams})
    return ranked

def choose_voices(solutions,rows,restbindings):
    assignments=[q for s in solutions for q in assign_voices(s,rows,restbindings)]
    if not assignments:return None
    minimum=min(q['label_transfer_count']for q in assignments)
    unique={json.dumps(q['streams'],sort_keys=True):q for q in assignments if q['label_transfer_count']==minimum}
    return next(iter(unique.values()))if len(unique)==1 else None
