import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32/unseen-different-engraving'
sealed=json.loads((OUT/'first-inference-frozen-result.json').read_text());candidate=Path(sealed['candidate']);assert hashlib.sha256(candidate.read_bytes()).hexdigest()==sealed['candidate_sha256']
reference=ET.parse(OUT/'evaluation-only-publisher.musicxml').findall('part/measure');actual=ET.parse(candidate).findall('part/measure')
selected=[(i,m)for i,m in enumerate(reference,1)if m.get('number','').isdigit()and 64<=int(m.get('number'))<=84];assert len(selected)==21
empty=[i for i,m in enumerate(actual,1)if all(c.tag in ['barline','print','attributes'] for c in m)]
assert empty==[4,6,23,25] and all(len(actual[i-1])>0 for i in empty)
musical=[i for i in range(1,len(actual)+1)if i not in empty];assert len(musical)==21
record={'entire_preselected_page':True,'source_mapping_visually_verified':True,'source_labels':[64,84],'source_printed_bars':21,'reference_is_unfolded':False,'reference_has_pickup_number0':True,'reference_measure_index_is_source_label_plus1':True,'reference_retains_both_volta_endings':True,'source_pdf_footer_matches_original_lilypond':'Mutopia-2011/11/13-23','source_system_labels':[64,68,73,79],'source_system_bar_counts':[4,5,6,6],'candidate_bar_count':25,'extra_barline_only_measures':empty,'alignment_is_evaluation_only':True,'candidate_never_rewritten':True,'structural_page_pass':False,'bars':[{'source_label':int(m.get('number')),'reference_measure_index':i,'candidate_measure_index':ci}for(i,m),ci in zip(selected,musical)]}
(OUT/'reference-map.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
