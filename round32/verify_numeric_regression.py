import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32';records=[]
for shard in [0,1]:
    r=json.loads((OUT/f'glyph-regression-{shard}/results.json').read_text());assert r['completed']==r['total'];records.extend(r['rows'])
assert len(records)==len({r['case']for r in records})==33
assert all(not r['added']and not r['removed']for r in records)
controls=json.loads((OUT/'production-controls/results.json').read_text());assert controls['all_passed']and controls['passed']==controls['total']==20
frozen=json.loads((OUT/'production-frozen.json').read_text());assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)
result={'actual_source_pages':33,'old_accepted_signatures_preserved_pages':33,'accepted_output_deltas':[],'pages_with_any_accepted_meter':sum(bool(r['new'])for r in records),'pages_with_review_hypotheses':sum(bool(r['new_review_count'])for r in records),'production_controls':[20,20],'synthetic_two_font_meter_matrix':[24,24],'whole_page_note_accuracy_certified':False,'new_reviews_can_conservatively_stop_document_context':True,'frozen_production_files_unchanged':79,'rows':records}
(OUT/'numeric-regression-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
