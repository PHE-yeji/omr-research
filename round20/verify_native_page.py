"""Per-bar independent import: actual playback, written control and grace pitch.

Both references and candidates pass through the same importer. The no-grace
copy is evaluation only and does not replace the actual playback comparison.
"""
import collections,copy,hashlib,json,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round20/native-first';OUT.mkdir(exist_ok=True)
ref=ROOT/'round20/new-work/evaluation-only-last-page.musicxml'
paths={'reference':ref,'baseline':ROOT/'round20/first-inference/baseline/page-04/source.musicxml','candidate':ROOT/'round20/first-inference/page-04/source.candidate.musicxml'}
def excerpt(path,mi,no_grace):
    root=ET.parse(path).getroot();part=root.find('part');mm=part.findall('measure');context={}
    for m in mm[:mi-1]:
        for attrs in m.findall('attributes'):
            for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
    for i,m in enumerate(mm,1):
        if i!=mi:part.remove(m)
    m=part.find('measure');attrs=ET.Element('attributes')
    for c in context.values():
        if c.tag=='time'and m.find('attributes/time')is not None:continue
        attrs.append(c)
    m.insert(0,attrs)
    if no_grace:
        for note in list(m.findall('note')):
            if note.find('grace')is not None:m.remove(note)
    return ET.tostring(root,encoding='unicode')
def read(xml):
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml)
    rows=kit.renderToTimemap();ss={};ee={}
    mei=ET.fromstring(kit.getMEI());ns={'m':'http://www.music-encoding.org/ns/mei'};gn=mei.findall('.//m:note[@grace]',ns);gid={n.get('{http://www.w3.org/XML/1998/namespace}id')for n in gn}
    for r in rows:
        for i in r.get('on',[]):ss[i]=Fraction(r['qstamp']).limit_denominator(10080)
        for i in r.get('off',[]):ee[i]=Fraction(r['qstamp']).limit_denominator(10080)
    events=collections.Counter()
    for i,t in ss.items():
        v=kit.getMIDIValuesForElement(i)
        if v and i in ee and i not in gid:events[v['pitch'],t,ee[i]-t]+=1
    graces=[]
    for n in gn:
        v=kit.getMIDIValuesForElement(n.get('{http://www.w3.org/XML/1998/namespace}id'))
        if v:graces.append(v['pitch'])
    return events,graces
dump=lambda cc:[{'midi':p,'written_onset':str(t),'duration':str(d),'count':v}for(p,t,d),v in cc.items()]
rows=[]
for mi in range(1,12):
    data={}
    for mode in ['actual_playback','written_time_no_grace_control']:
        records={k:read(excerpt(path,mi,mode!='actual_playback'))for k,path in paths.items()};expected,graces=records['reference'];data[mode]={}
        for name in ['baseline','candidate']:
            actual,gg=records[name];data[mode][name]={'expected_timed_notes':sum(expected.values()),'observed_timed_notes':sum(actual.values()),'exact_pitch_time_duration_matches':sum((expected&actual).values()),'timed_events_equal':actual==expected,'missing':dump(expected-actual),'extra':dump(actual-expected)}
            if mode=='actual_playback':data[mode][name].update(expected_grace_pitches=graces,observed_grace_pitches=gg,grace_sequence_equal=graces==gg)
    row={'local_measure':mi,'source_label':mi+51,**data};rows.append(row);print(json.dumps({'source_label':mi+51,'native_actual_candidate':data['actual_playback']['candidate']['exact_pitch_time_duration_matches'],'native_written_candidate':data['written_time_no_grace_control']['candidate']['exact_pitch_time_duration_matches']}),flush=True)
totals={}
for mode in ['actual_playback','written_time_no_grace_control']:
    totals[mode]={name:{'expected':sum(r[mode][name]['expected_timed_notes']for r in rows),'observed':sum(r[mode][name]['observed_timed_notes']for r in rows),'exact_matches':sum(r[mode][name]['exact_pitch_time_duration_matches']for r in rows),'complete_bars':sum(r[mode][name]['timed_events_equal']for r in rows)}for name in ['baseline','candidate']}
result={'work':'Frozen new Op15No2 lastpage','independent_importer':'Verovio actual timemap/MIDI; per-measure context retained','totals':totals,'rows':rows,'full_page_pass':all(r['written_time_no_grace_control']['candidate']['timed_events_equal']and r['actual_playback']['candidate']['grace_sequence_equal']for r in rows),'no_grace_copy_is_evaluation_only':True,'general_goal_complete':False}
(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(totals,indent=2))
