"""Complete actual beam groups when pairwise rail tracing cannot cover an end."""
import itertools
from source_continuous_stacks import read as rails

def extend(gray,rows,existing,u):
    links=list(existing);covered={i for b in links for i in b['ordinals']}
    for si in sorted({r['staff_index']for r in rows}):
        rr=sorted([r for r in rows if r['staff_index']==si],key=lambda r:r['x'])
        for width in range(len(rr),1,-1):
            for start in range(len(rr)-width+1):
                group=rr[start:start+width];ids={r['ordinal']for r in group}
                if ids<=covered:continue
                stems=[r['value']['stem']for r in group];levels={r['value']['beam_level']for r in group};directions={s['direction']for s in stems}
                if len(levels)!=1 or len(directions)!=1 or any(not .7*u<b['x']-a['x']<8*u for a,b in zip(stems,stems[1:])):continue
                x1,x2=stems[0]['x'],stems[-1]['x'];slope=(stems[-1]['free_y']-stems[0]['free_y'])/(x2-x1);intercept=stems[0]['free_y']-slope*x1
                if abs(slope)>.5 or any(abs(s['free_y']-(slope*s['x']+intercept))>.25*u for s in stems):continue
                beam={'slope':slope,'intercept':intercept,'attacks':[{'stem_x':r['value']['stem']['x'],'heads':[{'head_id':r['ordinal'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':r['value']['stem']['direction']}]}for r in group]};proof=rails(gray,beam,u)
                if proof is None or proof['count']!=next(iter(levels)):continue
                covered|=ids;links.append({'ordinals':sorted(ids),'actual_rail':proof['actual_rails'][0],'stack':proof,'whole_actual_stem_group_traced':True})
    return links,covered
