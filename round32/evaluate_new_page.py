"""Evaluate all preselected printed bars; reference map is explicit and saved.

This utility never changes any inference output or inference implementation.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32/unseen-different-engraving'
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sealed=load(OUT/'first-inference-frozen-result.json');candidate=Path(sealed['candidate'])
assert sha(candidate)==sealed['candidate_sha256']
assert all(sha(r['path'])==r['sha256']for r in load(OUT/'frozen-before-acquisition.json'))
mapping=load(OUT/'reference-map.json');assert mapping['entire_preselected_page']
rows=mapping['bars'];assert [r['source_label'] for r in rows]==list(range(64,85))
reference=OUT/'evaluation-only-publisher.musicxml';original=ET.parse(reference).getroot()
part=original.find('part');mm=part.findall('measure');contexts=[];context={}
for m in mm:
    contexts.append(copy.deepcopy(context))
    for a in m.findall('attributes'):
        for c in a:context[c.tag,c.get('number','')]=copy.deepcopy(c)
order={tag:i for i,tag in enumerate(['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style'])}
def merge_context(m,context):
    context=copy.deepcopy(context)
    for a in m.findall('attributes'):
        for c in a:context[c.tag,c.get('number','')]=copy.deepcopy(c)
        m.remove(a)
    a=ET.Element('attributes');a.extend(sorted(context.values(),key=lambda c:order.get(c.tag,999)));m.insert(0,a)
for m in list(mm):part.remove(m)
for local,row in enumerate(rows,1):
    index=row['reference_measure_index'];m=copy.deepcopy(mm[index-1]);m.set('number',str(local));merge_context(m,contexts[index-1]);part.append(m)
excerpt=OUT/'evaluation-only-last-page.musicxml';ET.ElementTree(original).write(excerpt,encoding='utf-8',xml_declaration=True)
fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes']
rhythm=['measure_index','staff','onset','duration','type','actual_notes','normal_notes','grace']
count=lambda e,ff:collections.Counter(tuple(n[k] for k in ff)for n in e if not n['rest'])
_,expected=analyze(excerpt);(OUT/'reference-events.json').write_text(json.dumps(expected,indent=2))
baseline=OUT/f"first-inference/baseline/page-{sealed['selected_page']:02}/source.musicxml"
all_checks=[];validator=schema()
for name,path in [('baseline',baseline),('frozen_candidate',candidate)]:
    valid=validator.validate(etree.parse(str(path)))
    schema_errors=[]if valid else [str(e)for e in validator.error_log]
    if name=='frozen_candidate':assert valid,schema_errors
    _,raw=analyze(path)
    index_map={r['candidate_measure_index']:i for i,r in enumerate(rows,1)}
    assert all(n['measure_index']in index_map for n in raw)
    observed=[{**n,'measure_index':index_map[n['measure_index']]}for n in raw]
    ec,oc=count(expected,fields),count(observed,fields);rr=[]
    for mi,row in enumerate(rows,1):
        ee=[n for n in expected if n['measure_index']==mi];oo=[n for n in observed if n['measure_index']==mi];a,b=count(ee,fields),count(oo,fields)
        inventory=lambda v:count(v,['staff','step','alter','octave'])
        rr.append({'source_label':row['source_label'],'reference_measure_index':row['reference_measure_index'],'expected_notes':sum(a.values()),'observed_notes':sum(b.values()),'strict_matches':sum((a&b).values()),'note_rhythm_matches':sum((count(ee,rhythm)&count(oo,rhythm)).values()),'pitch_staff_inventory_matches':sum((inventory(ee)&inventory(oo)).values()),'complete_measure':a==b,'missing':[dict(zip(fields,k))for k in (a-b).elements()],'extra':[dict(zip(fields,k))for k in (b-a).elements()]})
    all_checks.append({'name':name,'candidate':str(path),'schema_valid':valid,'schema_errors':schema_errors,'source_notes':sum(ec.values()),'observed_notes':sum(oc.values()),'strict_matches':sum((ec&oc).values()),'raw_unaligned_measure_index_matches':sum((ec&count(raw,fields)).values()),'complete_bars':sum(r['complete_measure']for r in rr),'bars':len(rr),'music_events_aligned_page_pass':ec==oc,'full_page_pass':ec==oc and mapping['structural_page_pass'],'extra_barline_only_measures':mapping['extra_barline_only_measures'],'rows':rr})
def one_measure(path,mi,strip_repeats=False):
    root=ET.parse(path).getroot();p=root.find('part');measures=p.findall('measure');context={}
    for m in measures[:mi-1]:
        for a in m.findall('attributes'):
            for c in a:context[c.tag,c.get('number','')]=copy.deepcopy(c)
    for i,m in enumerate(measures,1):
        if i!=mi:p.remove(m)
    assert p.find('measure')is not None;merge_context(p.find('measure'),context)
    if strip_repeats:
        for b in p.find('measure').findall('barline'):
            for c in list(b):
                if c.tag in ['repeat','ending']:b.remove(c)
    return ET.tostring(root,encoding='unicode')
def native(xml):
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml)
    starts={};ends={}
    for r in kit.renderToTimemap():
        for key in r.get('on',[]):starts[key]=Fraction(r['qstamp']).limit_denominator(10080)
        for key in r.get('off',[]):ends[key]=Fraction(r['qstamp']).limit_denominator(10080)
    return collections.Counter((kit.getMIDIValuesForElement(key)['pitch'],t,ends[key]-t)for key,t in starts.items()if key in ends and kit.getMIDIValuesForElement(key))
native_rows=[]
for mi,row in enumerate(rows,1):
    ref=native(one_measure(excerpt,mi));values={}
    for name,path in [('baseline',baseline),('candidate',candidate)]:
        obs=native(one_measure(path,row['candidate_measure_index']));dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':v}for(p,t,d),v in cc.items()]
        values[name]={'expected':sum(ref.values()),'observed':sum(obs.values()),'matches':sum((ref&obs).values()),'complete':ref==obs,'missing':dump(ref-obs),'extra':dump(obs-ref)}
    native_rows.append({'source_label':row['source_label'],**values})
native_totals={name:{'expected':sum(r[name]['expected']for r in native_rows),'observed':sum(r[name]['observed']for r in native_rows),'matches':sum(r[name]['matches']for r in native_rows),'complete_bars':sum(r[name]['complete']for r in native_rows)}for name in ['baseline','candidate']}
control_rows=[]
for mi,row in enumerate(rows,1):
    ref=native(one_measure(excerpt,mi,True));values={}
    for name,path in [('baseline',baseline),('candidate',candidate)]:
        obs=native(one_measure(path,row['candidate_measure_index'],True));values[name]={'expected':sum(ref.values()),'observed':sum(obs.values()),'matches':sum((ref&obs).values()),'complete':ref==obs}
    control_rows.append({'source_label':row['source_label'],**values})
control_totals={name:{'expected':sum(r[name]['expected']for r in control_rows),'observed':sum(r[name]['observed']for r in control_rows),'matches':sum(r[name]['matches']for r in control_rows),'complete_bars':sum(r[name]['complete']for r in control_rows)}for name in ['baseline','candidate']}
result={'work':'Scott Joplin Maple Leaf Rag, Mutopia LilyPond2011 last page','entire_preselected_page':True,'source_labels':[64,84],'frozen_before_work_identification':True,'candidate_sealed_before_reference_acquisition':True,'frozen_files_unchanged':139,'schema_valid':True,'comparisons':all_checks,'independent_importer':verovio.toolkit().getVersion(),'native_totals':native_totals,'native_rows':native_rows,'native_no_repeat_evaluation_only_totals':control_totals,'native_no_repeat_evaluation_only_rows':control_rows,'native_no_repeat_control_is_not_original_playback_success':True,'first_inference_preserved':True,'reference_map':mapping,'general_goal_complete':False}
(OUT/'first-page-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'comparisons':[{k:v for k,v in r.items()if k!='rows'}for r in all_checks],'native_totals':native_totals,'native_no_repeat_control_totals':control_totals},indent=2))
