"""Repair a decoder-slot collision using source-supported beam continuity.

Physical staff positions can change within one logical voice. A sustained
note already using the destination staff must not delay an incoming voice.
Preserve all written values/pitches; change only a proved scheduler wait.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'homr'),str(ROOT.parent/'optimal-omr/scripts')]
import homr.music_xml_generator as generator
from homr.transformer.vocabulary import EncodedSymbol
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from beam_graph import physical_line
from preserved_staff import scale_time
from normalize_musicxml import normalize
from xml_events import analyze

def head_ink(gray,assignment,unit,filled=True):
    x,y=assignment['head']['center']
    dx,dy=(.34,.24)if filled else(.65,.45)
    xa=max(0,round(x-dx*unit));xb=min(gray.shape[1],round(x+dx*unit))
    ya=max(0,round(y-dy*unit));yb=min(gray.shape[0],round(y+dy*unit))
    patch=gray[ya:yb,xa:xb]
    support=float(np.mean(patch<150))if patch.size else 0
    return {'box':[xa,ya,xb-xa,yb-ya],'ink_fraction':support,'accepted':support>(.45 if filled else .12),
            'filled_head_required':filled,'actual_source_pixels':True}

def symbols(voices):
    result=[]
    for pi,voice in enumerate(voices,1):
        ss=[]
        for ti,t in enumerate(voice):
            s=EncodedSymbol(**{k:t[k]for k in ['rhythm','pitch','lift','articulation','slur','position']})
            s._source_token=(pi,ti)
            if t.get('image_coordinates')is not None:s.image_coordinates=tuple(t['image_coordinates'])
            ss.append(s)
        result.append(ss)
    return result

def trace(voices):
    rows=[]
    for pi,voice in enumerate(symbols(voices),1):
        clock=generator.GroupClock();mi=1;active=[]
        groups=generator.split_mixed_chords(generator.add_tuplet_start_stop(generator.group_into_chords(voice)))
        for group in groups:
            rhythm=group.symbols[0].rhythm
            if 'barline'in rhythm or'repeat'in rhythm:
                mi+=1;clock=generator.GroupClock();active=[];continue
            if not rhythm.startswith(('note','rest')):continue
            timed=clock._timed(group)
            if not timed:continue
            before=clock.time*4
            positions={s.position for s in timed}
            blockers=[r for r in active if r['position']in positions and r['end']>before]
            gap=clock.wait_for_voices(group)*4;start=clock.time*4
            if gap:
                rows.append({'part':pi,'measure':mi,'tokens':[s._source_token[1]for s in timed],
                   'positions':sorted(positions),'before_wait':str(before),'gap':str(gap),'actual_start':str(start),
                   'blockers':[{**r,'start':str(r['start']),'end':str(r['end'])}for r in blockers]})
            for s in timed:active.append({'token_index':s._source_token[1],'position':s.position,'start':start,'end':start+4*s.get_duration().fraction})
            clock.advance(group)
    return rows

def replay(voices,proposals):
    base=generator.GroupClock;build_note=generator.build_note_or_rest
    selected={(p['part'],tuple(sorted(p['wait_group_tokens']))):p for p in proposals}
    fired=[];seen=[]
    class SourceClock(base):
        def wait_for_voices(self,group):
            timed=self._timed(group)
            if timed:
                pi=timed[0]._source_token[0];key=(pi,tuple(sorted(s._source_token[1]for s in timed)))
                seen.append(key)
                proposal=selected.get(key)
                if proposal is not None:
                    free=max((self.voice_free.get(s.position,Fraction(0))for s in timed),default=Fraction(0))
                    gap=max(free-self.time,Fraction(0))
                    assert self.time*4==Fraction(proposal['before_wait'])and gap*4==Fraction(proposal['removed_gap'])
                    self.sounding=[end for end in self.sounding if end>self.time];fired.append(key)
                    return Fraction(0)
            return super().wait_for_voices(group)
    def tagged(s,*args,**kwargs):
        n=build_note(s,*args,**kwargs);identity=getattr(s,'_source_token',None)
        if identity is not None:n.set('omr-clock-token',str(identity[0])+':'+str(identity[1]))
        return n
    try:
        generator.GroupClock=SourceClock;generator.build_note_or_rest=tagged
        root=generator.generate_xml(generator.XmlGeneratorArguments(),symbols(voices),'')
    finally:generator.GroupClock=base;generator.build_note_or_rest=build_note
    # The owning writer simulates the same groups while inferring divisions
    # and nominators, then schedules them again for XML. Each invocation must
    # see exactly the verified pre-wait clock; repeated simulations are valid.
    assert set(fired)==set(selected),{'selected':list(selected),'fired':fired,'last_seen':seen[-12:]}
    return root

def endpoint(measure,division):
    cursor=Fraction(0);last=Fraction(0);end=Fraction(0)
    for c in measure:
        if c.tag=='attributes'and c.findtext('divisions'):division=int(c.findtext('divisions'))
        elif c.tag in['forward','backup']:cursor+=Fraction(int(c.findtext('duration')),division)*(1 if c.tag=='forward'else-1)
        elif c.tag=='note':
            onset=last if c.find('chord')is not None else cursor
            if c.find('chord')is None:last=onset
            d=Fraction(int(c.findtext('duration','0')),division);end=max(end,onset+d)
            if c.find('chord')is None and c.find('grace')is None:cursor+=d
    return end

def plan(image,primary,tokens,segmentation,beams,exclude_measures=()):
    voices=json.loads(Path(tokens).read_text());root=ET.parse(primary).getroot();gray=cv2.imread(str(image),0)
    notes,rejections=align(root,voices)
    if rejections:raise ValueError('Unverified generator provenance prevents source-clock repair')
    per_system=sum(int(p.findtext('measure/attributes/staves','1'))for p in root.findall('part'));offsets={};offset=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=offset;offset+=int(p.findtext('measure/attributes/staves','1'))
    assignments,_=assign(notes,segmentation,[],gray,per_system,offsets,written_index)
    byhead={a['head_id']:(ni,notes[ni],a)for ni,a in assignments.items()if not a['assignment_ambiguous']and not a.get('reading_order_conflict')}
    bytoken={(n['part'],n['token']['token_index']):(ni,n,assignments.get(ni))for ni,n in enumerate(notes)}
    stats,events=analyze(primary);unit=beams['unit'];ink=(gray<110).astype(np.uint8)*255;source_beams=[]
    for b in beams['beams']:
        if b['attack_count']<2 or any(len(a['head_ids'])!=1 for a in b['attacks']):continue
        ids=[a['head_ids'][0]for a in b['attacks']]
        if len(set(ids))!=len(ids)or any(h not in byhead for h in ids):continue
        mapped=sorted([byhead[h]for h in ids],key=lambda row:row[2]['head']['center'][0]);nn=[n for ni,n,a in mapped]
        head_pixels=[head_ink(gray,a,unit)for ni,n,a in mapped]
        if not all(h['accepted']for h in head_pixels):continue
        if len({(n['part'],n['measure'],a['staff_index'])for ni,n,a in mapped})!=1:continue
        if len({(n['duration'],n['token']['position'],n['node'].findtext('type'))for n in nn})!=1:continue
        if any(n['grace']or n['chord']for n in nn):continue
        levels={a.get('physical_beam_count',1)for a in b['attacks']}
        if len(levels)!=1:continue
        level=next(iter(levels))
        if nn[0]['node'].findtext('type')!={1:'eighth',2:'16th',3:'32nd',4:'64th'}.get(level):continue
        # Re-read the actual rail. A cached graph cannot supply erased ink.
        x1,x2=b['x_start'],b['x_end'];line=[x1,b['slope']*x1+b['intercept'],x2,b['slope']*x2+b['intercept']]
        physical=physical_line(ink,line,unit)
        if physical is None:continue
        onsets=[Fraction(n['onset'])for n in nn];d=Fraction(nn[0]['duration'])
        if onsets!=[onsets[0]+i*d for i in range(len(nn))]:continue
        source_beams.append({'beam_id':b['id'],'part':nn[0]['part'],'measure':nn[0]['measure'],'staff_index':mapped[0][2]['staff_index'],
          'staff':nn[0]['staff'],'position':nn[0]['token']['position'],'logical_voice':nn[0]['voice'],
          'tokens':[n['token']['token_index']for n in nn],'head_ids':[a['head_id']for ni,n,a in mapped],
          'head_centers':[a['head']['center']for ni,n,a in mapped],
          'actual_source_head_pixels':head_pixels,
          'start':str(onsets[0]),'end':str(onsets[-1]+d),'duration':str(d),'attack_count':len(nn),
          'physical_beam_count':level,'actual_source_rail':physical,'source_x_start':mapped[0][2]['head']['center'][0],
          'source_x_end':mapped[-1][2]['head']['center'][0]})
    waits=trace(voices);proposals=[];review=[]
    for wait in waits:
        pi,mi=wait['part'],wait['measure']
        if mi in set(exclude_measures):continue
        if sum(w['part']==pi and w['measure']==mi for w in waits)!=1:continue
        original=[e for e in events if e['part']==pi and e['measure_index']==mi]
        if not original:continue
        times=[t for t in stats['time_changes']if t['part']==pi and t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));end=max(Fraction(e['onset'])+Fraction(e['duration'])for e in original)
        gap=Fraction(wait['gap']);before=Fraction(wait['before_wait'])
        if end<=meter or end-gap!=meter:continue
        options=[]
        for current in source_beams:
            if current['part']!=pi or current['measure']!=mi or current['tokens'][0]not in wait['tokens']or current['start']!=wait['actual_start']:continue
            if current['end']!=str(end):continue
            prior=[b for b in source_beams if b['part']==pi and b['measure']==mi and b['staff_index']//per_system==current['staff_index']//per_system
              and b['staff_index']!=current['staff_index']and b['end']==str(before)
              and (b['duration'],b['attack_count'],b['physical_beam_count'])==(current['duration'],current['attack_count'],current['physical_beam_count'])]
            for previous in prior:
                dx=current['source_x_start']-previous['source_x_end']
                spacing=float(np.median(np.diff([p[0]for p in previous['head_centers']])))
                if not .35*spacing<dx<2.5*spacing or dx>6*unit:continue
                established=[b for b in source_beams if b['part']==pi and b['measure']==mi and b['staff_index']==previous['staff_index']
                  and b['position']==previous['position']and b['end']==previous['start']and b['duration']==previous['duration']and b['attack_count']==previous['attack_count']]
                if len(established)!=1:continue
                blockers=[]
                for block in wait['blockers']:
                    mapped=bytoken.get((pi,block['token_index']))
                    if mapped is None:continue
                    ni,n,a=mapped
                    if a is not None and not a['assignment_ambiguous']and a['staff_index']==current['staff_index']and n['voice']!=previous['logical_voice']and head_ink(gray,a,unit,False)['accepted']:
                        blockers.append({'token_index':block['token_index'],'head_id':a['head_id'],'center':a['head']['center'],
                          'baseline_voice':n['voice'],'start':block['start'],'end':block['end']})
                if not blockers:continue
                others=[]
                for ti in wait['tokens']:
                    if ti==current['tokens'][0]:continue
                    mapped=bytoken.get((pi,ti))
                    if mapped is None:continue
                    ni,n,a=mapped
                    if a is None or a['assignment_ambiguous']:continue
                    if a['staff_index']==previous['staff_index']and abs(a['head']['center'][0]-current['source_x_start'])<.75*unit and head_ink(gray,a,unit)['accepted']:
                        others.append({'token_index':ti,'head_id':a['head_id'],'center':a['head']['center']})
                if not others:continue
                options.append({'part':pi,'measure':mi,'before_wait':str(before),'removed_gap':str(gap),'wait_group_tokens':wait['tokens'],
                  'continued_voice':previous['logical_voice'],'continuation_tokens':current['tokens'],
                  'incoming_source_beam':current,'preceding_source_beam':previous,'established_preceding_beam':established[0],
                  'independent_sustained_voice_blockers':blockers,'simultaneous_source_chord_partners':others,
                  'original_endpoint':str(end),'meter_quarters':str(meter),'corrected_endpoint':str(end-gap),
                  'basis':'separate_logical_voice_continues_across_physical_staff_while_destination_voice_sustains'})
        if len(options)==1:proposals.append(options[0])
        else:review.append({'part':pi,'measure':mi,'reason':'scheduler_wait_without_unique_complete_source_voice_continuation','candidate_count':len(options)})
    replacements=[]
    if proposals:
        regenerated=replay(voices,proposals)
        for p in proposals:
            fresh=regenerated.findall('part')[p['part']-1].findall('measure')[p['measure']-1]
            division=1
            for m in regenerated.findall('part')[p['part']-1].findall('measure')[:p['measure']]:
                for aa in m.findall('attributes'):
                    if aa.findtext('divisions'):division=int(aa.findtext('divisions'))
            assert endpoint(fresh,division)==Fraction(p['meter_quarters'])
            replacements.append({'part':p['part'],'measure':p['measure'],'source_division':division,'xml':ET.tostring(fresh,encoding='unicode')})
    return {'source':str(image),'primary':str(primary),'proposals':proposals,'replacement_measures':replacements,'review':review,
      'raw_scheduler_waits':waits,'source_beam_groups_validated':len(source_beams),'reference_used':False,
      'pitches_note_count_and_durations_must_be_preserved':True,'arbitrary_polyphony_supported':False,'automatic_publication_approved':False}

def apply(plan,candidate,output):
    if not plan['replacement_measures']:
        if Path(candidate).resolve()!=Path(output).resolve():Path(output).write_bytes(Path(candidate).read_bytes())
        result={**plan,'changed_measures':[],'timing_or_voice_changes':[],'musical_pitch_written_duration_count_preserved':True,
                'candidate_sha256':hashlib.sha256(Path(output).read_bytes()).hexdigest()}
        Path(output).with_suffix('.source-clock-audit.json').write_text(json.dumps(result,indent=2));return result
    root=ET.parse(candidate).getroot();source=ET.parse(plan['primary']).getroot();changed=[]
    for replacement in plan['replacement_measures']:
        pi,mi=replacement['part'],replacement['measure'];part=root.findall('part')[pi-1];old=part.findall('measure')[mi-1]
        primary=source.findall('part')[pi-1].findall('measure')[mi-1];fresh=ET.fromstring(replacement['xml'])
        current_notes=old.findall('note');source_notes=primary.findall('note');new_notes=fresh.findall('note')
        assert len(current_notes)==len(source_notes)==len(new_notes)
        proposal=next(p for p in plan['proposals']if p['part']==pi and p['measure']==mi)
        division=1
        for m in part.findall('measure')[:mi]:
            for aa in m.findall('attributes'):
                if aa.findtext('divisions'):division=int(aa.findtext('divisions'))
        factor=Fraction(division,replacement['source_division']);assert factor.denominator==1
        scale_time(fresh,int(factor));nn=0
        attrs=lambda node:[c for c in node if c.tag not in ['note','forward','backup']]
        old_other=attrs(old);new_other=attrs(fresh)
        assert [c.tag for c in old_other]==[c.tag for c in new_other]
        other_index=0;new_children=[]
        for c in fresh:
            if c.tag=='note':
                current=current_notes[nn];baseline=source_notes[nn];nn+=1
                for query in ['pitch/step','pitch/octave','staff','type']:
                    assert current.findtext(query)==baseline.findtext(query)
                assert Fraction(int(current.findtext('duration','0')),division)==Fraction(int(baseline.findtext('duration','0')),replacement['source_division'])
                node=copy.deepcopy(current);identity=c.get('omr-clock-token');voice=c.findtext('voice','1')
                if identity is not None and int(identity.split(':')[1])in proposal['continuation_tokens']:voice=proposal['continued_voice']
                v=node.find('voice')
                if v is not None:v.text=voice
                new_children.append(node)
            elif c.tag in ['forward','backup']:new_children.append(c)
            else:new_children.append(copy.deepcopy(old_other[other_index]));other_index+=1
        old[:]=new_children;changed.append({'part':pi,'measure':mi})
    _,before=analyze(candidate);raw=Path(output).with_suffix('.clock-raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink();_,after=analyze(output)
    invariant=lambda ee:[{k:v for k,v in e.items()if k not in ['onset','voice','accidental']}for e in ee]
    assert invariant(before)==invariant(after)
    edits=[{'event_index':i,'part':a['part'],'measure':a['measure_index'],'staff':a['staff'],
       'old_onset':a['onset'],'new_onset':b['onset'],'old_voice':a['voice'],'new_voice':b['voice']}
       for i,(a,b)in enumerate(zip(before,after))if (a['onset'],a['voice'])!=(b['onset'],b['voice'])]
    targets={(p['part'],p['measure'])for p in plan['proposals']}
    assert all((e['part'],e['measure'])in targets for e in edits)
    result={**plan,'changed_measures':changed,'timing_or_voice_changes':edits,'musical_pitch_written_duration_count_preserved':True,
      'candidate_sha256':hashlib.sha256(Path(output).read_bytes()).hexdigest()}
    Path(output).with_suffix('.source-clock-audit.json').write_text(json.dumps(result,indent=2));return result
