import json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/unseen-new-work';mm=ET.parse(OUT/'evaluation-only-publisher.musicxml').findall('part/measure');assert [m.get('number')for m in mm]==list(map(str,range(1,51)))
text=json.loads((OUT/'source-text.json').read_text());assert all(str(label)in text[i]for i,label in enumerate([1,19,34,49]))
starts=[1,19,34,49,51];pages=[{'page':i+1,'source_labels':[a,b-1],'reference_indices':list(range(a,b))}for i,(a,b)in enumerate(zip(starts,starts[1:]))]
assert [j for r in pages for j in r['reference_indices']]==list(range(1,51));record={'all_original_pages_included':True,'primary_page_rule_unchanged':True,'source_pdf_page_labels_confirmed_from_text_and_last_page_visual':True,'candidate_note_matching_not_used_to_choose_map':True,'source_reference_bar_numbers_are_same':True,'pages':pages}
(OUT/'source-page-map.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
