"""Serialize a proved lane while preserving all other timed events and content."""
import collections,copy,hashlib,json,math,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_temporal_notes import read
from source_actual_rests import events as rests
from source_counterstem_export import semantic
from normalize_musicxml import normalize
from xml_events import analyze
from source_quantized_clock import VALUES
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def protected(node):
    node=copy.deepcopy(node)
    for tag in['duration','time-modification']:
        for child in node.findall(tag):node.remove(child)
    for notation in node.findall('notations'):
        for child in notation.findall('tuplet'):notation.remove(child)
    return semantic(node)
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
    if not plan.get('proposals'):
        target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[],'review':plan.get('review',[]),'reference_used':False,'abstained_without_mutating_candidate':True}
    for source in plan['source_inputs']:assert sha(source['path'])==source['sha256'],'Source changed'
    if sha(candidate)!=plan['candidate_sha256']:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[{'reason':'candidate_changed_or_already_applied'}]}
    root=ET.parse(candidate).getroot();old=read(root);before=analyze(candidate)[1];changed={};withheld=[];accepted=[]
    for p in plan['proposals']:
        rr=p['rows'];voice=p['voice'];mi=p['measure'];actual=[i for i,n in enumerate(old)if n['measure']==mi and n['voice']==voice];valid=True
        if not p['complete_source_lane']or not p['no_gaps_or_fillers']or not p['all_lane_source_heads_owned']or {r['ordinal']for r in rr}!=set(actual)or len({r['head_id']for r in rr})!=len(rr):valid=False
        cursor=F(0)
        for r in sorted(rr,key=lambda r:r['x']):
            n=old[r['ordinal']]
            if any(n[k]!=r['source_note'][k]for k in FIELDS)or n['grace']or n['chord']or F(r['onset'])!=cursor:valid=False
            value=r['value'];expected=VALUES[value['type']]*(F(3,2)if value['dots']else 1)
            if F(r['duration'])!=expected or(value['type'],value['dots'])!=(n['node'].findtext('type'),len(n['node'].findall('dot'))):valid=False
            if value.get('flag')and(not value['flag']['accepted']or value['beam_level']!=value['flag']['level']or value['type']!={1:'eighth',2:'16th',3:'32nd',4:'64th'}[value['flag']['level']]):valid=False
            cursor+=F(r['duration'])
        meter=p['source_meter']
        if cursor!=F(p['bar_length'])or cursor!=F(meter['numerator']*4,meter['denominator']):valid=False
        if any(d['classification']['accepted']for b in p['source_full_beam_groups']for d in b['digit_candidates']):valid=False
        if not valid:withheld.append({'measure':mi,'voice':voice,'reason':'source_lane_identity_clock_or_numeric_proof_conflict'});continue
        accepted.append(p)
        for r in rr:changed[r['ordinal']]=r
    if not accepted:target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':withheld,'reference_used':False}
    grid=math.lcm(*(int(d.text)for d in root.findall('part/measure/attributes/divisions')),*[F(r['duration']).denominator for r in changed.values()],*[F(r['onset']).denominator for r in changed.values()]);oldindex={id(n['node']):i for i,n in enumerate(old)};division=1;unchanged={i:copy.deepcopy(m)for i,m in enumerate(root.findall('part/measure'),1)if i not in{p['measure']for p in accepted}}
    for mi,m in enumerate(root.findall('part/measure'),1):
        if mi in unchanged:
            for d in m.findall('attributes/divisions'):division=int(d.text)
            continue
        cursor=F(0);last=F(0);streams=collections.defaultdict(list);extras=[];prefix=[];tail=[];previous=None;end=F(0)
        for order,child in enumerate(list(m)):
            if child.tag in['backup','forward']:cursor+=F(int(child.findtext('duration')),division)*(-1 if child.tag=='backup'else 1);continue
            node=copy.deepcopy(child)
            if child.tag=='attributes':
                if child.findtext('divisions'):division=int(child.findtext('divisions'));node.find('divisions').text=str(grid)
                if cursor==0:prefix.append(node)
                else:extras.append({'onset':cursor,'order':order,'node':node,'staff':next((c.get('number','1')for c in node.findall('clef')),'1')})
                continue
            if child.tag=='note':
                chord=child.find('chord')is not None;grace=child.find('grace')is not None;onset=last if chord else cursor
                if not chord:last=onset
                duration=F(int(child.findtext('duration','0')),division);voice=child.findtext('voice','1');staff=child.findtext('staff','1');ordinal=oldindex.get(id(child));row=changed.get(ordinal);wanted_onset=F(row['onset'])if row else onset;wanted_duration=F(row['duration'])if row else duration
                if node.find('duration')is not None:node.find('duration').text=str(int(wanted_duration*grid))
                if row:
                    for c in node.findall('time-modification'):node.remove(c)
                    for c in node.findall('notations'):
                        for q in c.findall('tuplet'):c.remove(q)
                if chord:
                    if previous is None or previous['onset']!=wanted_onset or previous['voice']!=voice:raise ValueError('Cross-voice chord identity unproved')
                    previous['nodes'].append(node)
                else:
                    previous={'onset':wanted_onset,'duration':F(0)if grace else wanted_duration,'order':order,'nodes':[node],'voice':voice,'staff':staff};streams[voice].append(previous)
                end=max(end,wanted_onset+wanted_duration)
                if not chord and not grace:cursor+=duration
                continue
            if child.tag=='barline':tail.append(node);continue
            if child.tag=='print'and cursor==0:prefix.append(node);continue
            if node.findtext('offset')is not None:node.find('offset').text=str(int(F(node.findtext('offset'))*grid/division))
            extras.append({'onset':cursor,'order':order,'node':node,'staff':node.findtext('staff','1')})
        # An interior divisions declaration contains only a unit conversion.
        # Restore previous units immediately after the changed measure so other
        # measures keep their original nodes and division semantics.
        attribute=ET.Element('attributes');ET.SubElement(attribute,'divisions').text=str(grid);prefix.insert(0,attribute)
        voices=sorted(streams,key=lambda v:(int(v)if v.isdigit()else 999,v))
        for extra in extras:
            explicit=extra['node'].findtext('voice');options=[v for v in voices if any(e['staff']==extra['staff']for e in streams[v])];streams[explicit if explicit in streams else options[0]if options else voices[0]].append(extra)
        children=prefix;now=F(0)
        def jump(wanted,voice,staff):
            nonlocal now
            if wanted!=now:
                c=ET.Element('forward'if wanted>now else'backup');ET.SubElement(c,'duration').text=str(int(abs(wanted-now)*grid))
                if wanted>now:ET.SubElement(c,'voice').text=voice;ET.SubElement(c,'staff').text=staff
                children.append(c);now=wanted
        for voice in voices:
            jump(F(0),voice,streams[voice][0]['staff'])
            for item in sorted(streams[voice],key=lambda e:(e['onset'],e['order'])):
                jump(item['onset'],voice,item['staff'])
                if 'nodes'in item:children.extend(item['nodes']);now+=item['duration']
                else:children.append(item['node'])
        jump(end,voices[-1],streams[voices[-1]][0]['staff']);children.extend(tail);reset=ET.Element('attributes');ET.SubElement(reset,'divisions').text=str(division);children.append(reset);m[:]=children
    raw=target.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,target);newtree=ET.parse(target);new=read(newtree.getroot());assert len(old)==len(new);newby=collections.defaultdict(list)
    for n in new:newby[tuple(n[k]for k in FIELDS)].append(n)
    for i,n in enumerate(old):
        expected={k:n[k]for k in FIELDS};r=changed.get(i)
        if r:expected.update(onset=r['onset'],duration=r['duration'])
        matches=newby[tuple(expected[k]for k in FIELDS)];assert len(matches)==1,(i,expected)
        if r:assert protected(n['node'])==protected(matches[0]['node']),'Pitched content or expression changed'
        else:assert semantic(n['node'])==semantic(matches[0]['node']),'Other note changed'
    # Unit-conversion attributes may change through normalization; other
    # musical event inventories must remain exactly equal outside the lane.
    after=analyze(target)[1];excluded=lambda e:(e['measure_index'],e['voice'])in{(p['measure'],p['voice'])for p in accepted}and not e['rest'];counter=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee if not excluded(e));assert counter(before)==counter(after),'Other timed events changed'
    return {'changes':[{'measure':p['measure'],'voice':p['voice'],'retained_pitched_notes':len(p['rows']),'changed_timing_ordinals':[r['ordinal']for r in p['rows']if(r['onset'],r['duration'])!=(r['source_note']['onset'],r['source_note']['duration'])],'all_other_timed_events_preserved':True}for p in accepted],'withheld':withheld,'reference_used':False,'no_pitched_notes_added_or_deleted':True,'candidate_sha256':sha(target)}
