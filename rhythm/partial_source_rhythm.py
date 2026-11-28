"""Source-supported local triplets and two-stem shared-head written values.

Limited to complete single-note beams. An explicit printed3 seeds a3:2
sequence; a second equal, complete beam may omit the repeated numeral when
the actual generator replay uniquely repairs the bar. Score references are
never loaded. Unsupported polyphony is retained for review.
"""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'homr'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_clock import replay,head_ink,endpoint
from beam_graph import physical_line
from beam_groups import stroke_stack
from tuplet_digits import detect as read_digits
from dual_stem_values import read as read_dual_stems
from normalize_musicxml import normalize
from xml_events import analyze

def note_rows(root):
    """All notes AND rests with their generator token identities and exact onsets."""
    result=[]
    for pi,p in enumerate(root.findall('part'),1):
        division=1
        for mi,m in enumerate(p.findall('measure'),1):
            cursor=Fraction(0);last=Fraction(0)
            for n in m:
                if n.tag=='attributes'and n.findtext('divisions'):division=int(n.findtext('divisions'))
                elif n.tag in ['forward','backup']:cursor+=Fraction(int(n.findtext('duration')),division)*(1 if n.tag=='forward'else-1)
                elif n.tag=='note':
                    chord=n.find('chord')is not None;onset=last if chord else cursor
                    if not chord:last=onset
                    duration=Fraction(int(n.findtext('duration','0')),division)
                    result.append({'part':pi,'measure':mi,'onset':str(onset),'duration':str(duration),'node':n,
                        'staff':n.findtext('staff','1'),'voice':n.findtext('voice','1'),
                        'step':n.findtext('pitch/step'),'octave':n.findtext('pitch/octave'),
                        'rest':n.find('rest')is not None,'type':n.findtext('type'),
                        'dots':len(n.findall('dot')),'chord':chord,'grace':n.find('grace')is not None,
                        'identity':n.get('omr-clock-token')})
                    if not chord and n.find('grace')is None:cursor+=duration
    return result

def signature(r):
    return tuple(r[k]for k in ['part','measure','onset','duration','staff','voice','step','octave','rest','type','dots','chord','grace'])

def divisions(root,pi,mi):
    division=1
    for m in root.findall('part')[pi-1].findall('measure')[:mi]:
        for a in m.findall('attributes'):
            if a.findtext('divisions'):division=int(a.findtext('divisions'))
    return division

def plan(image,primary,tokens,segmentation,beams,exclude_measures=()):
    voices=json.loads(Path(tokens).read_text());root=ET.parse(primary).getroot();gray=cv2.imread(str(image),0)
    notes,reject=align(root,voices)
    if reject:raise ValueError('Exact baseline generator provenance required')
    offsets={};offset=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=offset;offset+=int(p.findtext('measure/attributes/staves','1'))
    assignments,contexts=assign(notes,segmentation,[],gray,offset,offsets,written_index)
    owned={a['head_id']:(i,notes[i],a)for i,a in assignments.items()if not a['assignment_ambiguous']and not a.get('reading_order_conflict')}
    unit=beams['unit'];ink=(gray<110).astype(np.uint8)*255;groups=[];review=[]
    for b in beams['beams']:
        attacks=list(b['attacks']);trimmed=0
        # A preceding stream can be established by its fully owned tail.
        # Never reconstruct or count an ambiguous leading physical attack.
        while attacks and(len(attacks[0]['head_ids'])!=1 or attacks[0]['head_ids'][0]not in owned):attacks.pop(0);trimmed+=1
        if len(attacks)<2 or any(len(a['head_ids'])!=1 for a in attacks):continue
        ids=[a['head_ids'][0]for a in attacks]
        if len(set(ids))!=len(ids)or any(h not in owned for h in ids):continue
        mapped=sorted([owned[h]for h in ids],key=lambda r:r[2]['head']['center'][0]);nn=[n for i,n,a in mapped]
        if len({(n['part'],n['measure'],a['staff_index'])for i,n,a in mapped})!=1:continue
        if nn[0]['measure']in exclude_measures:continue
        # XML chord membership can combine simultaneous voices. A physical
        # single-head beam attack, already checked above, establishes this
        # stream independently of that serializer marker.
        if any(n['grace']or n['node'].find('time-modification')is not None for n in nn):continue
        if len({(n['duration'],n['token']['position'],n['node'].findtext('type'))for n in nn})!=1:continue
        levels={a['physical_beam_count']for a in attacks}
        if len(levels)!=1:continue
        level=next(iter(levels))
        if nn[0]['node'].findtext('type')!={1:'eighth',2:'16th',3:'32nd'}.get(level):continue
        pixels=[head_ink(gray,a,unit)for i,n,a in mapped]
        if not all(x['accepted']for x in pixels):continue
        # Hough hypotheses may extend past the last actual stem into blank
        # paper. Verify the real span between these owned physical stems.
        x1,x2=min(a['stem_x']for a in attacks),max(a['stem_x']for a in attacks)
        rail=physical_line(ink,[x1,b['slope']*x1+b['intercept'],x2,b['slope']*x2+b['intercept']],unit)
        if rail is None:continue
        # Recount every stack on the actual image, not the cached graph.
        stacks=[stroke_stack(gray,a['stem_x'],b['slope']*a['stem_x']+b['intercept'],b['slope']*a['stem_x']+b['intercept'],unit)for a in attacks]
        if any(s['count']!=level for s in stacks):continue
        tt=[n['token']['token_index']for n in nn]
        groups.append({'beam_id':b['id'],'part':nn[0]['part'],'measure':nn[0]['measure'],'staff_index':mapped[0][2]['staff_index'],
            'staff':nn[0]['staff'],'position':nn[0]['token']['position'],'voice':nn[0]['voice'],
            'tokens':tt,'head_ids':[a['head_id']for i,n,a in mapped],'centers':[a['head']['center']for i,n,a in mapped],
            'duration':nn[0]['duration'],'written_kern':2**(level+2),'beam_count':level,
            'leading_ambiguous_attacks_excluded_from_context':trimmed,
            'start':nn[0]['onset'],'end':str(Fraction(nn[-1]['onset'])+Fraction(nn[-1]['duration'])),
            'actual_source_rail':rail,'actual_source_heads':pixels,'actual_source_stacks':stacks})
    digits={d['beam_id']:d for d in read_digits(image,beams)}
    _,events=analyze(primary);baseline=replay(voices,[]);base_rows=note_rows(baseline)
    candidates=[]
    for first in groups:
        dg=digits.get(first['beam_id']);dc=dg.get('classification',{})if dg else{}
        if first['leading_ambiguous_attacks_excluded_from_context']or len(first['tokens'])!=3 or not dc.get('accepted')or dc.get('value')!=3:continue
        # The preceding complete ordinary beam establishes this stream. The
        # partial group must begin strictly inside the bar, never at its start.
        previous=[g for g in groups if (g['part'],g['measure'],g['staff_index'],g['position'])==(first['part'],first['measure'],first['staff_index'],first['position'])
            and g['end']==first['start']and g['centers'][-1][0]<first['centers'][0][0]and g['beam_count']==first['beam_count']]
        if len(previous)!=1 or Fraction(first['start'])<=0:continue
        spacing=float(np.median(np.diff([p[0]for p in first['centers']])))
        if spacing<=0 or max(np.diff([p[0]for p in first['centers']]))>1.6*min(np.diff([p[0]for p in first['centers']])):continue
        continuations=[g for g in groups if (g['part'],g['measure'],g['staff_index'],g['duration'],g['beam_count'])==(first['part'],first['measure'],first['staff_index'],first['duration'],first['beam_count'])
            and not g['leading_ambiguous_attacks_excluded_from_context']and len(g['tokens'])==3 and .5*spacing<g['centers'][0][0]-first['centers'][-1][0]<2.5*spacing
            and min(g['tokens'])>max(first['tokens'])]
        # Test a single explicit group and, when unique, its equal adjacent
        # continuation. Only one replay may fit the meter exactly.
        trials=[[first]]+([[first,continuations[0]]]if len(continuations)==1 else[])
        pi,mi=first['part'],first['measure'];ee=[e for e in events if e['part']==pi and e['measure_index']==mi]
        stats,_=analyze(primary);times=[t for t in stats['time_changes']if t['part']==pi and t['measure_index']<=mi]
        if not times:continue
        time=times[-1]
        if not str(time['beats']).isdigit()or not str(time['beat_type']).isdigit():continue
        meter=Fraction(int(time['beats'])*4,int(time['beat_type']))
        if max(Fraction(e['onset'])+Fraction(e['duration'])for e in ee)<=meter:continue
        exact=[]
        for trial in trials:
            modified=copy.deepcopy(voices);edits=[]
            for g in trial:
                for ti in g['tokens']:
                    t=modified[pi-1][ti];new='note_'+str(g['written_kern']*3//2)
                    edits.append({'part':pi,'token':ti,'old_rhythm':t['rhythm'],'new_rhythm':new,'old_position':t['position'],'new_position':first['position']})
                    t['rhythm']=new;t['position']=first['position']
            generated=replay(modified,[]);fresh=generated.findall('part')[pi-1].findall('measure')[mi-1]
            div=divisions(generated,pi,mi)
            if endpoint(fresh,div)!=meter:continue
            actual=[r for r in note_rows(generated)if r['part']==pi and r['measure']==mi]
            # Changed durations may move only scheduler-dependent onsets.
            # No note/rest may be created or removed by a token rewrite.
            before=[r for r in base_rows if r['part']==pi and r['measure']==mi]
            if collections.Counter(r['identity']for r in before)!=collections.Counter(r['identity']for r in actual):continue
            exact.append({'part':pi,'measure':mi,'kind':'partial_measured_triplets','edits':edits,
                'groups':trial,'preceding_group':previous[0],'printed_digit':dg,'ratio':[3,2],
                'meter_quarters':str(meter),'meter_source':'baseline_context_not_pixel_certified',
                'source_division':div,'xml':ET.tostring(fresh,encoding='unicode')})
        if len(exact)==1:candidates.append(exact[0])
        else:review.append({'part':pi,'measure':mi,'reason':'nonunique_or_no_exact_partial_tuplet_replay','exact_trials':len(exact)})
    # A missing assignment may be a second voice of an owned unison head.
    # Keep the global one-to-one assignment intact and prove this exception.
    beam_by_head=collections.defaultdict(list)
    for g in groups:
        for h in g['head_ids']:beam_by_head[h].append(g)
    for i,n in enumerate(notes):
        if i in assignments or n['measure']in exclude_measures or n['grace']or n['chord']:continue
        if n['token']['rhythm']not in ['note_8','note_16','note_32']:continue
        matching=[(oi,on,a)for h,(oi,on,a)in owned.items()if
            (on['part'],on['measure'],on['staff'],on['onset'],on['step'],on['octave'])==
            (n['part'],n['measure'],n['staff'],n['onset'],n['step'],n['octave'])
            and on['token']['position']!=n['token']['position']and Fraction(on['duration'])<Fraction(n['duration'])]
        if len(matching)!=1:continue
        oi,on,a=matching[0];point=n['token'].get('image_coordinates')
        if point is None or abs(point[0]-a['head']['center'][0])>.75*unit or abs(point[1]-a['head']['center'][1])>2*unit:continue
        gg=beam_by_head[a['head_id']]
        if len(gg)!=1:continue
        b=next(b for b in beams['beams']if b['id']==gg[0]['beam_id'])
        evidence=read_dual_stems(gray,a,segmentation['staffs'][a['staff_index']],b,unit)
        if evidence is None or evidence['up_beam_count']!=gg[0]['beam_count']:continue
        pi,mi,ti=n['part'],n['measure'],n['token']['token_index'];modified=copy.deepcopy(voices);modified[pi-1][ti]['rhythm']='note_4'
        freshroot=replay(modified,[]);fresh=freshroot.findall('part')[pi-1].findall('measure')[mi-1]
        div=divisions(freshroot,pi,mi)
        candidates.append({'part':pi,'measure':mi,'kind':'shared_head_two_stems','edits':[{'part':pi,'token':ti,
            'old_rhythm':n['token']['rhythm'],'new_rhythm':'note_4','old_position':n['token']['position'],'new_position':n['token']['position']}],
            'borrowed_head_id':a['head_id'],'existing_short_voice_token':on['token']['token_index'],'actual_two_stem_evidence':evidence,
            'source_division':div,'xml':ET.tostring(fresh,encoding='unicode')})
    counts=collections.Counter((c['part'],c['measure'])for c in candidates)
    proposals=[c for c in candidates if counts[c['part'],c['measure']]==1]
    return {'primary':str(primary),'source':str(image),'proposals':proposals,'review':review,
        'baseline_tagged_xml':ET.tostring(baseline,encoding='unicode'),'reference_used':False,
        'source_groups_validated':len(groups),'source_groups':groups,'arbitrary_polyphony_supported':False}

def apply(plan,candidate,output):
    _,before=analyze(candidate)
    root=ET.parse(candidate).getroot();tagged=ET.fromstring(plan['baseline_tagged_xml']);baseline=note_rows(tagged)
    current=note_rows(root);by_signature=collections.defaultdict(list)
    for r in current:by_signature[signature(r)].append(r)
    targets={(p['part'],p['measure'])for p in plan['proposals']};by_id={}
    for r in baseline:
        if (r['part'],r['measure'])not in targets:continue
        matches=by_signature[signature(r)]
        if not matches:raise ValueError('Candidate changed target provenance before local rhythm repair')
        by_id[r['identity']]=matches.pop(0)['node']
    # Use one exact integer grid per part, including all original active grids.
    for pi,p in enumerate(root.findall('part'),1):
        proposals=[c for c in plan['proposals']if c['part']==pi]
        if not proposals:continue
        grid=math.lcm(*(int(a.findtext('divisions'))for a in p.findall('measure/attributes')if a.findtext('divisions')),
                      *(c['source_division']for c in proposals))
        old_div=1
        for m in p.findall('measure'):
            for c in m:
                if c.tag=='attributes'and c.findtext('divisions'):old_div=int(c.findtext('divisions'))
                for e in c.iter():
                    if e.tag in ['duration','offset']and e.text:
                        value=Fraction(e.text)*grid/old_div;assert value.denominator==1;e.text=str(value.numerator)
                    elif e.tag=='divisions':e.text=str(grid)
        for proposal in proposals:
            mi=proposal['measure'];old=p.findall('measure')[mi-1];fresh=ET.fromstring(proposal['xml']);factor=Fraction(grid,proposal['source_division'])
            for e in fresh.iter():
                if e.tag in ['duration','offset']and e.text:
                    value=Fraction(e.text)*factor;assert value.denominator==1;e.text=str(value.numerator)
                elif e.tag=='divisions':e.text=str(grid)
            other=[c for c in old if c.tag not in ['note','forward','backup']]
            fresh_other=[c for c in fresh if c.tag not in ['note','forward','backup']]
            assert [c.tag for c in other]==[c.tag for c in fresh_other]
            j=0;children=[]
            for c in fresh:
                if c.tag=='note':
                    identity=c.get('omr-clock-token');assert identity in by_id
                    n=copy.deepcopy(by_id[identity])
                    # Replayed rhythm and voice; preserve candidate pitch,
                    # accidentals, expressive notations and actual stem tags.
                    for tag in ['duration','voice','type','dot','time-modification','beam']:
                        for e in list(n.findall(tag)):n.remove(e)
                    for e in c:
                        if e.tag in ['duration','voice','type','dot','time-modification','beam']:n.append(copy.deepcopy(e))
                    notation=n.find('notations')
                    if notation is not None:
                        for e in list(notation.findall('tuplet')):notation.remove(e)
                    for e in c.findall('notations/tuplet'):
                        if notation is None:notation=ET.SubElement(n,'notations')
                        notation.append(copy.deepcopy(e))
                    children.append(n)
                elif c.tag in ['forward','backup']:children.append(c)
                else:children.append(copy.deepcopy(other[j]));j+=1
            old[:]=children
    raw=Path(output).with_suffix('.partial-raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink()
    _,after=analyze(output)
    musical_count=lambda rows:collections.Counter(tuple(e[k]for k in ['part','measure_index','staff','rest','step','alter','octave','grace'])for e in rows)
    assert musical_count(before)==musical_count(after),'Rhythm repair must preserve every pitch and rest'
    outside=lambda rows:collections.Counter(json.dumps(e,sort_keys=True)for e in rows if(e['part'],e['measure_index'])not in targets)
    assert outside(before)==outside(after),'Unselected measures changed'
    audit={k:v for k,v in plan.items()if k!='baseline_tagged_xml'}
    audit.update(changed_measures=[{'part':p,'measure':m}for p,m in sorted(targets)],
        candidate_sha256=hashlib.sha256(Path(output).read_bytes()).hexdigest())
    Path(output).with_suffix('.partial-rhythm-audit.json').write_text(json.dumps(audit,indent=2));return audit
