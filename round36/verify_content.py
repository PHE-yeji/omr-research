import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36';sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
def normalized(node):
    node=copy.deepcopy(node)
    for n in node.iter():n.text=n.text.strip()if n.text and n.text.strip()else None;n.tail=None
    return ET.tostring(node,encoding='unicode')
def expressions(measure):
    return collections.Counter(normalized(c)for n in measure.findall('note')for c in n if c.tag not in ['pitch','rest','duration','voice','type','dot','time-modification','chord','grace','beam','stem','staff','accidental'])
before=ROOT/'round34/unseen-new-work/first-inference/page-01/source.candidate.musicxml';after=OUT/'page1-alternating-development.musicxml';a=ET.parse(before).findall('part/measure');b=ET.parse(after).findall('part/measure');assert len(a)==len(b);rows=[]
for mi in [15,17]:
    assert expressions(a[mi-1])==expressions(b[mi-1]);rows.append({'raw_measure':mi,'all_current_ties_slurs_articulations_and_other_note_children_preserved':True,'note_count_before':len(a[mi-1].findall('note')),'note_count_after':len(b[mi-1].findall('note'))})
unchanged=[i for i in range(1,len(a)+1)if i not in [15,17]];ae=analyze(before)[1];be=analyze(after)[1];assert [r for r in ae if r['measure_index']in unchanged]==[r for r in be if r['measure_index']in unchanged]
r={'changed_raw_measures':[15,17],'unchanged_measure_event_lists':len(unchanged),'expression_checks':rows,'source_note_pitch_count_duration_type_dots_staff_preserved':True,'full_expressions_accuracy_not_certified':True};(OUT/'expression-preservation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
