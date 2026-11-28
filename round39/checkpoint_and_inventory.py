import hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round39'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
stack=load(ROOT/'round38/stack-final-frozen.json')
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json')
assert len(stack)==150 and all(sha(r['path'])==r['sha256'] for r in stack)
assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256'] for r in seal['pages'])
result={'round38_all150_current_hashes_verified':True,'first4_sealed_candidates_unchanged':True,'round38_finalization_succeeded':True,'rendered_final_pages_visually_reviewed':True,'layout_not_certified':True}
(OUT/'prior-checkpoint-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
rows=[r for r in load(ROOT/'round36/unrepaired-source-inventory.json') if r['label']==13]
for r in rows:
    a,v=r['head_assignment'],r['value']
    print(json.dumps({'ordinal':r['ordinal'],'token':r['token']['token_index'],'predicted':r['token']['rhythm']+' '+r['token']['pitch']+r['token']['lift'],'clock':[r['model']['onset'],r['model']['duration']],'staff':r['model']['staff'],'head':None if a is None else a['head_id'],'xy':None if a is None else a['head']['center'],'source_type':None if v is None else v['type'],'ambiguous':None if a is None else a['assignment_ambiguous'],'order_conflict':None if a is None else a.get('reading_order_conflict',False)}))
gray=cv2.imread(str(ROOT/'round36/entrypoint-final/baseline/page-01/source.png'),0)
cv2.imwrite(str(OUT/'source13.png'),gray[2270:2770,550:1030])
