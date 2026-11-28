"""Read-only evaluation of sealed first predictions against source transcription.

No evaluated artifact is changed. Music21 imports the entire actual file.
Verovio MIDI is checked on the two clean, repeat-free cases only.
"""
import base64
import hashlib
import io
import json
import sys
import warnings
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

import mido
import verovio
from music21 import converter

from source_reference import REFERENCES

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'round9'))
from run_checks import schema
from lxml import etree

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
TYPES={F(1,4):('16th',0),F(1,2):('eighth',0),F(3,4):('eighth',1),
       F(1):('quarter',0),F(3,2):('quarter',1),F(2):('half',0)}

def expected(ref):
    measures=[]
    for i,text in enumerate(ref['measures'],1):
        onset=F(0);events=[]
        for token in text.split():
            pitch,d=token.split(':');duration=F(d);typ,dots=TYPES[duration]
            events.append(dict(measure=i,onset=str(onset),pitch=pitch,duration=str(duration),type=typ,dots=dots))
            onset+=duration
        events_total=F(ref['time'].split('/')[0])*4/F(ref['time'].split('/')[1])
        assert onset==events_total,(i,text)
        measures.append(dict(index=i,events=events,total=str(onset)))
    return measures

def xml_read(file):
    rt=E.parse(file).getroot();measures=[];div=F(1);key=None;time=None
    parts=rt.findall('part')
    for partidx,part in enumerate(parts,1):
        for i,m in enumerate(part.findall('measure'),1):
            cursor=F(0);onset=F(0);events=[];extent=F(0)
            for el in m:
                if el.tag=='attributes':
                    if el.find('divisions') is not None:div=F(el.findtext('divisions'))
                    if el.find('key/fifths') is not None:key=int(el.findtext('key/fifths'))
                    if el.find('time') is not None:
                        time=el.findtext('time/beats')+'/'+el.findtext('time/beat-type')
                elif el.tag in ['backup','forward']:
                    cursor+=(1 if el.tag=='forward' else -1)*F(el.findtext('duration','0'))/div
                elif el.tag=='note':
                    if el.find('chord') is None:onset=cursor
                    pp=el.find('pitch');duration=F(el.findtext('duration','0'))/div
                    pitch='rest' if pp is None else pp.findtext('step')+{'-2':'bb','-1':'b','0':'','1':'#','2':'##'}[pp.findtext('alter','0')]+pp.findtext('octave')
                    events.append(dict(measure=i,onset=str(onset),pitch=pitch,duration=str(duration),type=el.findtext('type'),dots=len(el.findall('dot'))))
                    if el.find('chord') is None:cursor+=duration
                    extent=max(extent,onset+duration)
            measures.append(dict(index=i,part=partidx,events=events,total=str(extent),key=key,time=time,
                                 barlines=[dict(location=b.get('location'),style=b.findtext('bar-style'),
                                                repeats=[x.attrib for x in b.findall('repeat')],endings=[x.attrib for x in b.findall('ending')])for b in m.findall('barline')]))
    return rt,measures,len(parts)

def signature(e):return(e['pitch'],e['duration'],e['type'],e['dots'])

def alignment(ref,actual):
    # Minimal edit alignment on the complete written event stream.
    n=len(ref);m=len(actual);dp=[[0]*(m+1)for _ in range(n+1)]
    for i in range(n+1):dp[i][0]=i
    for j in range(m+1):dp[0][j]=j
    for i in range(1,n+1):
        for j in range(1,m+1):dp[i][j]=min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(signature(ref[i-1])!=signature(actual[j-1])))
    edits=[];pairs=[];i=n;j=m
    while i or j:
        if i and j and dp[i][j]==dp[i-1][j-1]+(signature(ref[i-1])!=signature(actual[j-1])):
            pairs.append((ref[i-1],actual[j-1]))
            if signature(ref[i-1])!=signature(actual[j-1]):edits.append(dict(kind='substitution',expected=ref[i-1],actual=actual[j-1]))
            i-=1;j-=1
        elif i and dp[i][j]==dp[i-1][j]+1:
            edits.append(dict(kind='missing',expected=ref[i-1]));i-=1
        else:edits.append(dict(kind='extra',actual=actual[j-1]));j-=1
    return dict(edit_distance=dp[n][m],edits=list(reversed(edits)),
                aligned_equal_events=sum(signature(a)==signature(b)for a,b in pairs),
                aligned_equal_pitched_events=sum(a['pitch']!='rest' and signature(a)==signature(b)for a,b in pairs))

def midi_events(binary):
    mf=mido.MidiFile(file=io.BytesIO(binary));events=[]
    for track in mf.tracks:
        now=0;active={}
        for e in track:
            now+=e.time
            if e.type=='note_on' and e.velocity:active.setdefault((e.channel,e.note),[]).append(now)
            elif e.type=='note_off' or e.type=='note_on' and not e.velocity:
                starts=active.get((e.channel,e.note),[])
                if starts:
                    start=starts.pop(0);events.append(dict(midi=e.note,onset=str(F(start,mf.ticks_per_beat)),duration=str(F(now-start,mf.ticks_per_beat))))
    return sorted(events,key=lambda x:(F(x['onset']),x['midi'])),mf.ticks_per_beat

def midi_pitch(p):
    base={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p[0]]
    alter=p.count('#')-p.count('b')
    return (int(p[-1])+1)*12+base+alter

def import_file(file):
    with warnings.catch_warnings(record=True)as ws:
        warnings.simplefilter('always');score=converter.parse(str(file),forceSource=True)
    results=[]
    for part in score.parts:
        for i,measure in enumerate(part.getElementsByClass('Measure'),1):
            events=[]
            for note in measure.recurse().notesAndRests:
                pitches=['rest']if note.isRest else[p.step+('b'*(-int(p.accidental.alter))if p.accidental and p.accidental.alter<0 else '#'*(int(p.accidental.alter))if p.accidental else '')+str(p.octave)for p in note.pitches]
                for p in pitches:events.append(dict(measure=i,onset=str(F(note.getOffsetInHierarchy(measure))),pitch=p,duration=str(F(note.duration.quarterLength))))
            results.append(events)
    return results,[str(w.message)for w in ws]

def main():
    dest=ROOT/'evaluation-v1';dest.mkdir(exist_ok=False);rows=[];validator=schema()
    cases=[]
    for engine in ['homr','copisteria']:
        cases.extend((engine,'original',case,ROOT/f'{engine}-first-v1/{case}/page-01/source.musicxml')for case in REFERENCES)
        cases.append((engine,'right-crop','book-photo',ROOT/f'{engine}-right-crop-v1/book-photo-right-crop/page-01/source.musicxml'))
    for engine,variant,case,file in cases:
        ref=REFERENCES[case];em=expected(ref);ee=sum([m['events']for m in em],[])
        rt,measures,part_count=xml_read(file);ae=sum([m['events']for m in measures],[])
        match=alignment(ee,ae)
        bar_errors=[]
        for i in range(max(len(em),len(measures))):
            er=em[i]['events']if i<len(em)else[];ar=measures[i]['events']if i<len(measures)else[]
            if er!=ar:bar_errors.append(dict(measure_index=i+1,expected=er,actual=ar))
        notation=[]
        actual_final=measures[-1]['barlines']if measures else[]
        final_styles=[b['style']for b in actual_final if b['location']=='right']
        if final_styles!=[ref['final_barline']]:notation.append(dict(kind='final_barline',expected=ref['final_barline'],actual=final_styles))
        ending_open={};ending_problems=[]
        for m in measures:
            for b in m['barlines']:
                for e in b['endings']:
                    if e['type']=='start':ending_open[e['number']]=m['index']
                    elif e['number']not in ending_open:ending_problems.append(dict(kind='unmatched_ending_stop',measure=m['index'],ending=e))
                    else:ending_open.pop(e['number'])
        ending_problems.extend(dict(kind='unclosed_ending',number=k,start_measure=v)for k,v in ending_open.items())
        notation+=ending_problems
        wrong_context=[dict(measure=m['index'],key=m['key'],time=m['time'])for m in measures if m['key']!=ref['key']or m['time']!=ref['time']]
        valid=validator.validate(etree.parse(str(file)))
        imported,iw=import_file(file)
        imported_equal=imported==[[{k:e[k]for k in ['measure','onset','pitch','duration']}for e in m['events']]for m in em]
        folder=dest/f'{case}-{engine}-{variant}';folder.mkdir()
        tk=verovio.toolkit();tk.setOptions(dict(inputFrom='musicxml',pageWidth=2100,pageHeight=2970,scale=40,adjustPageHeight=True,header='none',footer='none',breaks='auto'))
        loaded=tk.loadFile(str(file));renders=[]
        if loaded:
            for page in range(1,tk.getPageCount()+1):
                p=folder/f'layout-{page:02}.svg';p.write_text(tk.renderToSVG(page),encoding='utf-8');renders.append(str(p))
        midi=None
        if loaded and case.startswith('clean'):
            binary=base64.b64decode(tk.renderToMIDI());(folder/'actual.mid').write_bytes(binary)
            got,tpq=midi_events(binary);want=[];elapsed=F(0)
            for e in ee:
                if e['pitch']!='rest':want.append(dict(midi=midi_pitch(e['pitch']),onset=str(elapsed),duration=e['duration']))
                elapsed+=F(e['duration'])
            midi_equal=len(got)==len(want)and all(a['midi']==b['midi']and F(a['onset'])==F(b['onset'])and abs(F(a['duration'])-F(b['duration']))<=F(1,tpq)for a,b in zip(got,want))
            midi=dict(events=got,expected=want,ticks_per_quarter=tpq,pitch_onset_and_duration_within_one_tick=midi_equal)
        row=dict(case=case,engine=engine,variant=variant,candidate=str(file),candidate_sha256=sha(file),
                 expected_pitched_notes=sum(e['pitch']!='rest'for e in ee),actual_pitched_notes=sum(e['pitch']!='rest'for e in ae),
                 expected_events=len(ee),actual_events=len(ae),expected_measures=len(em),actual_measures=len(measures),
                 part_count=part_count,sequence_comparison=match,strict_measure_events_equal=not bar_errors,
                 differing_measures=bar_errors,context_errors=wrong_context,notation_issues=notation,
                 entire_file_music21_import_core_equal=imported_equal,import_warnings=iw,
                 xsd_valid=valid,xsd_errors=[str(x)for x in validator.error_log],
                 rendered_files=renders,render_loaded=bool(loaded),render_log=tk.getLog(),midi=midi,
                 all_source_expressions_verified=False)
        rows.append(row)
        print(json.dumps({k:v for k,v in row.items()if k in ['case','engine','variant','expected_pitched_notes','actual_pitched_notes','expected_measures','actual_measures','strict_measure_events_equal','entire_file_music21_import_core_equal','notation_issues']},ensure_ascii=False),flush=True)
    preserved=all(sha(r['path'])==r['sha256']for r in json.loads((ROOT/'baseline-seal-v1.json').read_text()))
    assert preserved
    (dest/'results.json').write_text(json.dumps(dict(method='Nonblind independent visual source audit. All source events in written order. Musical event match is separate from notation and repeats.',cases=rows,baseline_seal_unchanged=preserved,general_goal_complete=False),ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':main()
