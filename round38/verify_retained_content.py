import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
before=ROOT/'round36/entrypoint-final/page-01/source.candidate.musicxml';after=OUT/'page1-alternating-development.musicxml';a=ET.parse(before).findall('part/measure');b=ET.parse(after).findall('part/measure')
def norm(node):
    node=copy.deepcopy(node)
    for n in node.iter():n.text=n.text.strip()if n.text and n.text.strip()else None;n.tail=None
    return ET.tostring(node,encoding='unicode')
def expression_counter(m):return collections.Counter(norm(c)for n in m.findall('note')for c in n if c.tag not in ['pitch','rest','duration','voice','type','dot','time-modification','chord','grace','beam','stem','staff','accidental'])
assert expression_counter(a[11])==expression_counter(b[11]);assert len(b[11].findall('note/pitch'))==len(a[11].findall('note/pitch'))+1;aa=analyze(before)[1];bb=analyze(after)[1];assert [e for e in aa if e['measure_index']!=12]==[e for e in bb if e['measure_index']!=12]
result={'source12_only':True,'one_additional_source_proved_head_role':True,'all_current_note_expressions_ties_slurs_preserved':True,'all_other_raw_page1_measures_event_lists_unchanged':len(a)-1,'all_other_written_pitch_values_kept':True,'not_full_expression_accuracy_certification':True};(OUT/'retained-content.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
