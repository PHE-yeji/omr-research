"""Locate continuous beam segments and associate actual tuplet numerals.

Primary rails can contain an ordinary eighth followed by secondary rails
over a tuplet. Geometry, not expected counts, defines the subgroup boundary.
"""
import copy
import cv2,numpy as np
from beam_graph import physical_line
from sloped_stacks import refine,read
from tuplet_digits import detect as digits

def discover(gray,graph):
    unit=graph['unit'];groups=[];beam_proofs=[]
    for b in graph['beams']:
        aa=sorted(b['attacks'],key=lambda a:a['stem_x'])
        if len(aa)<3:continue
        proof=refine(gray,b,unit)
        if proof:
            stacks=proof['actual_contact_stacks'];beam_proofs.append({'beam_id':b['id'],'proof':proof})
        else:
            stacks=[read(gray,a['stem_x'],b['slope']*a['stem_x']+b['intercept'],b['slope'],unit)for a in aa]
        counts=[s['count']for s in stacks]
        for level in range(1,max(counts,default=0)+1):
            runs=[]
            for i,count in enumerate(counts):
                if count<level:continue
                if not runs or i!=runs[-1][-1]+1:runs.append([])
                runs[-1].append(i)
            for ii in runs:
                if len(ii)<3:continue
                # Only the highest shared stack creates a duration subgroup.
                # A lower encompassing rail can still establish the eighth
                # prefix but must not duplicate the whole tuplet group.
                if all(counts[i]>level for i in ii):continue
                if any(counts[i]!=level for i in ii):continue
                sub=[aa[i]for i in ii];centers=[]
                direction=max([h['stem_direction']for a in sub for h in a['heads']],key=[h['stem_direction']for a in sub for h in a['heads']].count)
                for i in ii:
                    ss=stacks[i]['strokes'];outer=max(ss,key=lambda s:s['y'])if direction=='down'else min(ss,key=lambda s:s['y'])
                    offset=stacks[i].get('sample_side',1)*.615*unit
                    slope=proof['actual_rails'][0]['slope']if proof else b['slope']
                    centers.append((aa[i]['stem_x']+offset,outer['y']+slope*offset))
                slope,intercept=np.polyfit([p[0]for p in centers],[p[1]for p in centers],1);x1,x2=sub[0]['stem_x'],sub[-1]['stem_x']
                actual=physical_line((gray<130).astype(np.uint8)*255,[x1,slope*x1+intercept,x2,slope*x2+intercept],unit)
                if actual is None:continue
                candidate={**actual,'id':len(groups),'parent_beam_id':b['id'],'attack_count':len(sub),'attacks':copy.deepcopy(sub),
                           'source_attack_indices':ii,'actual_counts':[counts[i]for i in ii],'physical_beam_count':level}
                for a in candidate['attacks']:a['physical_beam_count']=level
                # Numerical association must use the actual group endpoints,
                # not the extended primary beam containing an eighth prefix.
                candidate['x_start']=x1;candidate['x_end']=x2;groups.append(candidate)
    dg=digits(gray,{'beams':groups,'unit':unit})
    return {'groups':groups,'digits':dg,'beam_stack_proofs':beam_proofs,'reference_used':False}
