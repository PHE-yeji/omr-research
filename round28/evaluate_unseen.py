"""Entire preselected unseen last page, labels86-94, no selected successes."""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
OUT=ROOT/'round28/unseen-op62';frozen=json.loads((OUT/'first-inference-frozen-result.json').read_text());candidate=Path(frozen['candidate']);assert hashlib.sha256(candidate.read_bytes()).hexdigest()==frozen['candidate_sha256'];code=json.loads((OUT/'frozen-before-acquisition.json').read_text());assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in code)
ref=OUT/'evaluation-only-publisher.musicxml';root=ET.parse(ref).getroot();part=root.find('part');mm=part.findall('measure');selected=[i for i,m in enumerate(mm,1)if str(m.get('number')).isdigit()and 86<=int(m.get('number'))<=94];assert selected==list(range(86,95));stats,revents=analyze(ref);expected=[{**e,'measure_index':selected.index(e['measure_index'])+1}for e in revents if e['measure_index']in selected];baseline=OUT/'first-inference/baseline/page-06/source.musicxml';fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes'];counter=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee);checks=[]
for name,file in [('baseline',baseline),('frozen_candidate',candidate)]:
    ss,events=analyze(file);target=[e for e in expected if not e['rest']];observed=[e for e in events if not e['rest']];ec,oc=counter(target),counter(observed);rows=[]
    for mi in range(1,10):
        ee=[e for e in target if e['measure_index']==mi];oo=[e for e in observed if e['measure_index']==mi];a,b=counter(ee),counter(oo);pitch=lambda v:collections.Counter((e['staff'],e['step'],e['alter'],e['octave'])for e in v);rows.append({'local_measure':mi,'source_label':mi+85,'expected_notes':len(ee),'observed_notes':len(oo),'strict_matches':sum((a&b).values()),'pitch_staff_inventory_matches':sum((pitch(ee)&pitch(oo)).values()),'complete_measure_pass':a==b,'missing':[dict(zip(fields,k))for k in(a-b).elements()],'extra':[dict(zip(fields,k))for k in(b-a).elements()]})
    checks.append({'name':name,'candidate':str(file),'source_notes':len(target),'observed_notes':len(observed),'strict_matches':sum((ec&oc).values()),'complete_page_pass':ec==oc,'rows':rows})
context={}
for m in mm[:selected[0]-1]:
    for attrs in m.findall('attributes'):
        for c in attrs:context[c.tag,c.get('number','')]=copy.deepcopy(c)
for i,m in enumerate(mm,1):
    if i not in selected:part.remove(m)
attrs=ET.Element('attributes')
for c in context.values():attrs.append(c)
part.find('measure').insert(0,attrs);excerpt=OUT/'evaluation-only-last-page.musicxml';ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
summary={'work':'Chopin Op62No1 Noctave last PDF page','source_page_labels':[86,94],'reference_selected_after_source_pdf_visual_review':True,'candidate_frozen_before_reference_acquired':True,'frozen131_files_unchanged':True,'comparisons':checks,'whole_page_accuracy_claimed':False,'general_goal_complete':False};(OUT/'first-page-evaluation.json').write_text(json.dumps(summary,indent=2));(OUT/'reference-events.json').write_text(json.dumps(expected,indent=2))
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns);paths={'reference':excerpt,'baseline':baseline,'candidate':candidate};native=[]
for mi in range(1,10):
    modes={}
    for mode in ['actual_playback','written_time_no_grace_control']:
        records={k:ns['read'](ns['excerpt'](file,mi,mode!='actual_playback'))for k,file in paths.items()};ee,gg=records['reference'];modes[mode]={}
        for name in ['baseline','candidate']:
            oo,graces=records[name];modes[mode][name]={'expected_timed':sum(ee.values()),'observed_timed':sum(oo.values()),'exact_matches':sum((ee&oo).values()),'timed_events_equal':ee==oo,'grace_sequence_equal':gg==graces,'expected_graces':gg,'observed_graces':graces,'missing':ns['dump'](ee-oo),'extra':ns['dump'](oo-ee)}
    native.append({'local_measure':mi,'source_label':mi+85,**modes})
totals={mode:{name:{'expected':sum(r[mode][name]['expected_timed']for r in native),'observed':sum(r[mode][name]['observed_timed']for r in native),'exact_matches':sum(r[mode][name]['exact_matches']for r in native),'complete_bars':sum(r[mode][name]['timed_events_equal']for r in native)}for name in ['baseline','candidate']}for mode in ['actual_playback','written_time_no_grace_control']};result={'rows':native,'totals':totals,'full_page_pass':all(r['actual_playback']['candidate']['timed_events_equal']and r['actual_playback']['candidate']['grace_sequence_equal']for r in native),'first_frozen_inference_preserved':True};(OUT/'native-first-results.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict_comparisons':[{k:v for k,v in r.items()if k!='rows'}for r in checks],'native_totals':totals,'full_page_pass':result['full_page_pass']},indent=2))
