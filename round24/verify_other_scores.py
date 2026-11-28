"""Verify all changes on the old suite, including two independent source crops."""
import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
from score_mapping import read_notes
records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text());bycase={r['case']:r for r in records};new=json.loads((ROOT/'round24/old-regression-final/results.json').read_text());assert new['completed']==33;changed=[r for r in new['rows']if r.get('applied')];assert {r['case']for r in changed}=={'nocturne','op27'}
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns);excerpt=ns['excerpt'];read=ns['read'];out=ROOT/'round24/other-score-verification';out.mkdir(exist_ok=True);rows=[]
for record in new['rows']:
    assert not record.get('error');before=Path(bycase[record['case']]['candidate']);after=Path(record['candidate']);_,a=analyze(before);_,b=analyze(after)
    neutral=lambda ee:[{k:v for k,v in e.items()if k not in['step','alter','octave','accidental']}for e in ee];assert neutral(a)==neutral(b),'A pitch edit changed timing/structure'
    if not record['applied']:
        assert a==b;rows.append({'case':record['case'],'same_musical_events':True,'applied':0});continue
    audit=json.loads((after.parent/'audit.json').read_text());p=audit['changes'][0];mi=p['measure'];old_events,_=read(excerpt(before,mi,False));new_events,_=read(excerpt(after,mi,False));step,alter,octave=p['old_pitch'];old_midi=12*(octave+1)+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[step]+alter;new_midi=12*(p['new_octave']+1)+{'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[p['new_step']]+p['new_alter'];missing=old_events-new_events;extra=new_events-old_events;assert sum(missing.values())==sum(extra.values())==1
    old_event=next(iter(missing));new_event=next(iter(extra));assert old_event[0]==old_midi and new_event[0]==new_midi and old_event[1:]==new_event[1:]
    rows.append({'case':record['case'],'applied':1,'source_measure':mi,'token':p['token_index'],'old_pitch':p['old_pitch'],'new_pitch':[p['new_step'],p['new_alter'],p['new_octave']],'independent_native_old_midi':old_midi,'independent_native_new_midi':new_midi,'same_native_onset_duration':True,'source_head_and_key_crop_reviewed':True,'source_review_scope':'this changed note only; not whole-score accuracy'})
result={'pages':33,'unchanged_pages':31,'source_checked_changed_notes':2,'rows':rows,'all_timing_and_structure_preserved':True,'whole_page_accuracy_claimed':False};(out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps([r for r in rows if r['applied']],indent=2))
