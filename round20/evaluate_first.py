"""Frozen new-work page: compare entire source page, never selected successes."""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
OUT=ROOT/'round20';ref=OUT/'new-work/evaluation-only-publisher.musicxml';root=ET.parse(ref).getroot();part=root.find('part');mm=part.findall('measure');selected=[i for i,m in enumerate(mm,1)if str(m.get('number')).isdigit()and 52<=int(m.get('number'))<=62]
assert len(selected)==11 and selected==list(range(selected[0],selected[-1]+1))
stats,revents=analyze(ref);expected=[{**e,'measure_index':selected.index(e['measure_index'])+1}for e in revents if e['measure_index']in selected]
candidate=OUT/'first-inference/page-04/source.candidate.musicxml';baseline=OUT/'first-inference/baseline/page-04/source.musicxml'
fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes'];counter=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee)
checks=[]
for name,file in [('baseline',baseline),('frozen_candidate',candidate)]:
    ss,events=analyze(file);target=[e for e in expected if not e['rest']];observed=[e for e in events if not e['rest']];ex,ob=counter(target),counter(observed)
    rows=[]
    for mi in range(1,12):
        ee=[e for e in target if e['measure_index']==mi];oo=[e for e in observed if e['measure_index']==mi];ec,oc=counter(ee),counter(oo)
        pitch=lambda rr:collections.Counter((e['staff'],e['step'],int(float(e['alter'])),e['octave'])for e in rr)
        ep,op=pitch(ee),pitch(oo)
        rows.append({'local_measure':mi,'source_measure_label':mi+51,'expected_pitches':len(ee),'observed_pitches':len(oo),'exact_pitch_staff_time_type_ratio_matches':sum((ec&oc).values()),'pitch_staff_inventory_matches':sum((ep&op).values()),'complete_measure_pass':ec==oc,
                     'missing':[dict(zip(fields,k))for k in(ec-oc).elements()],'extra':[dict(zip(fields,k))for k in(oc-ec).elements()]})
    result={'name':name,'candidate':str(file),'candidate_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'source_notes':len(target),'observed_notes':len(observed),'exact_pitch_staff_time_type_ratio_matches':sum((ex&ob).values()),'complete_page_pass':ex==ob,'measures':rows,'whole_engraving_certified':False}
    checks.append(result)
context={}
for m in mm[:selected[0]-1]:
    for attrs in m.findall('attributes'):
        for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm,1):
    if i not in selected:part.remove(m)
attrs=ET.Element('attributes')
for c in context.values():attrs.append(c)
part.find('measure').insert(0,attrs);excerpt=OUT/'new-work/evaluation-only-last-page.musicxml';ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
result={'work':'Chopin Op15 No2 Noctave edition','scope':'Entire selected lastPDFpage, source labels52–62; no cherry-picked excerpts','source_page_note_events':len([e for e in expected if not e['rest']]),'reference_measure_indices':selected,
        'reference_acquired_only_after_frozen_inference':True,'frozen_inference_code_unchanged':True,'local_field_comparisons':checks,
        'interpretation':'Publisher MusicXML reference, additionally verify octave/grace interpretations by actual independent import and PDF inspection before final accuracy conclusions','general_goal_complete':False}
(OUT/'first-page-evaluation.json').write_text(json.dumps(result,indent=2));(OUT/'reference-events.json').write_text(json.dumps(expected,indent=2))
print(json.dumps({'source_notes':result['source_page_note_events'],'reference_indices':selected,'results':[{k:v for k,v in r.items()if k!='measures'}for r in checks]},indent=2))
