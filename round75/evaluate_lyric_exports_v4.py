"""Evaluate actual exported lyric nodes, separately from raw OCR strings."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round75'
sys.path.insert(0,str(ROOT/'round72'))
from evaluate_lyric_text_controls import distance
from source_lyric_export import characters

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cjk=lambda text:''.join(c for c in text if '\u4e00'<=c<='\u9fff')

def evaluate():
    reference=ROUND/'lyric-text-reference-v2.json'
    records=[]
    for case in load(reference)['rows']:
        folder=f'{case["work"]}/page-{case["page"]:02}'
        oldrows=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
        row=[r for r in oldrows if r['staff_index']==case['staff_index']][case['verse_index']]
        rid=row['row_id']
        packed=load(ROUND/'spacing-rows-v1'/folder/'rows.json')['rows']
        bound=load(ROUND/'spacing-rows-v3'/folder/'rows.json')['rows']
        text=lambda rows:''.join(c['text']for c in characters(next(r for r in rows if r['row_id']==rid)))
        oldplan=load(ROOT/'round74/lyric-candidates-v1'/folder/'audit.json')['plan']['proposals']
        added=load(ROUND/'lyric-additions-v4'/folder/'audit.json')['additions']
        old_xml=ROOT/'round74/combined-candidates-v2'/folder/'candidate.musicxml'
        new_xml=ROUND/'lyric-additions-v4'/folder/'candidate.musicxml'
        def actual(file,proposals):
            nodes={n.get('id'):n for n in ET.parse(file).getroot().iter('lyric')}
            rr=sorted([p for p in proposals if p['source_row_id']==rid],key=lambda p:p['note']['x'])
            for p in rr:assert p['id']in nodes
            return ''.join(cjk(nodes[p['id']].findtext('text',''))for p in rr)
        observations={'old_raw_ocr':text(oldrows),'packed_raw_ocr':text(packed),
            'bound_text_hypotheses':text(bound),'old_actual_export':actual(old_xml,oldplan),
            'new_actual_export':actual(new_xml,oldplan+added)}
        records.append({**case,'row_id':rid,'observations':observations,
            'edit_distances':{k:distance(case['text'],v)for k,v in observations.items()},
            'new_export_exact':observations['new_actual_export']==case['text'],
            'candidate':str(new_xml),'candidate_sha256':sha(new_xml)})
    result={'rows':records,'reference_characters':sum(len(r['text'])for r in records),
        'totals':{k:sum(r['edit_distances'][k]for r in records)for k in records[0]['edit_distances']},
        'new_export_exact_rows':sum(r['new_export_exact']for r in records),
        'reference_sha256':sha(reference),'reference_v1_mistranscribed_ai_corrected_to_source_lai':True,
        'known_development_rows_not_blind_test':True,'punctuation_performer_labels_excluded':True,
        'full_lyric_accuracy_verified':False,'melisma_accuracy_verified':False}
    (ROUND/'lyric-export-evaluation-v4.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='rows'},ensure_ascii=False,indent=2))
    return result

if __name__=='__main__':evaluate()
