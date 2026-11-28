"""Independent playback control with a shared tempo; never a candidate edit."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round27/common-tempo-evaluation';OUT.mkdir(exist_ok=True)
prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns)
paths={'reference':ROOT/'round20/new-work/evaluation-only-last-page.musicxml','candidate':ROOT/'round27/clock-v1/candidate.musicxml'};rows=[]
for tempo in [40,120]:
    measures=[]
    for mi in range(1,12):
        values={}
        for name,path in paths.items():
            root=ET.fromstring(ns['excerpt'](path,mi,False));m=root.find('part/measure')
            # Avoid the helper's synthetic empty attributes before a first
            # real staves definition; this changes no score attributes.
            for a in m.findall('attributes'):
                if not len(a):m.remove(a)
            for p in root.iter():
                for c in list(p):
                    if c.tag=='sound'and c.get('tempo'):p.remove(c)
            m.insert(1,ET.Element('sound',tempo=str(tempo)));xml=ET.tostring(root,encoding='unicode');values[name]=ns['read'](xml)
        expected,graces=values['reference'];actual,gg=values['candidate'];measures.append({'local_measure':mi,'source_label':mi+51,'expected_timed':sum(expected.values()),'observed_timed':sum(actual.values()),'exact_timed_matches':sum((expected&actual).values()),'all_timed_equal':expected==actual,'grace_pitch_sequence_equal':graces==gg})
    rows.append({'evaluation_only_common_tempo':tempo,'exact_timed_matches':sum(r['exact_timed_matches']for r in measures),'expected_timed':sum(r['expected_timed']for r in measures),'complete_timed_measures':sum(r['all_timed_equal']for r in measures),'rows':measures})
result={'candidate_file_unchanged':True,'reference_tempo_not_used_for_inference':True,'scope':'evaluation-only equal-tempo control, original actual scores still retained','rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps([{k:v for k,v in r.items()if k!='rows'}for r in rows],indent=2))
