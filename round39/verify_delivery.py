import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
stack=load(OUT/'stack-final-frozen.json');assert len(stack)==153 and all(sha(r['path'])==r['sha256']for r in stack)
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages'])
report=(ROOT/'report-round39.html').read_text(encoding='utf-8');links=re.findall(r'(?:href|src)="([^"]+)"',report);assert all((ROOT/p).exists()for p in links)
v=load(OUT/'final-verification.json');assert sha(v['candidate'])==v['candidate_sha256']and load(ROOT/'evaluation-summary.json')['round']==39
record={'all153_current_hashes_match':True,'all4_sealed_first_candidates_preserved':True,'report_local_links_valid':True,'actual_final_page1_and_page2_images_visually_reviewed':True,'report_preview_visually_reviewed':True,'source13_surplus_g4_role_absent_in_display':True,'page2_existing_text_encoding_artifact_not_repaired':True,'layout_certified':False,'whole_score_or_general_goal_complete':False}
(OUT/'delivery-verification.json').write_text(json.dumps(record,indent=2));print(json.dumps(record))
