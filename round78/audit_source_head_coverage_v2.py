"""Full28 diagnostic: independently segmented heads without emitted note owners.

These are review candidates, not certified omissions. Segmentation false heads,
shared/ambiguous detections, small ornaments and unsegmented real notes remain.
"""
import hashlib
import json
import sys
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial import cKDTree

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from octave_lines import staff_lines
from source_clock import head_ink
from source_backbone_values import stem

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'source-head-coverage-v2';out.mkdir(exist_ok=False);records=[]
    for page in load(ROUND/'final-candidates-v4/results.json')['pages']:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        segfile=ROOT/'round72/homr-first-v1'/folder/'segmentation.json';seg=load(segfile)
        source=ROOT/'round72/pages'/folder/'source.png';gray=cv2.imread(str(source),0)
        ownfile=ROOT/'round73/source-provenance-v1'/folder/'provenance.json'
        owned=[r['proof']for r in load(ownfile)['notes']if r['pitched']and r['proof']and r['proof'].get('source_box')]
        positions=[[(r['source_box'][0]+r['source_box'][2])/2,(r['source_box'][1]+r['source_box'][3])/2]for r in owned]
        tree=cKDTree(positions)
        recovered=load(ROUND/'music-recovery-v1'/folder/'audit.json')['insertions']
        recovered_ids={r['proposal']['independent_head_id']for r in recovered}
        review=[];covered=0;newly_covered=0
        for hi,h in enumerate(seg['heads']):
            x,y=h['center'];staff_index=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y))
            staff=seg['staffs'][staff_index];unit=float(np.median(np.diff(staff_lines(staff,x))))
            hits=tree.query_ball_point([x,y],.65*unit)
            if hits:covered+=1;continue
            if hi in recovered_ids:newly_covered+=1;continue
            ink=head_ink(gray,{'head':h},unit)
            positive=[]
            if ink['accepted']:
                for up in [True,False]:
                    s=stem(gray,h,unit,up)
                    if s:positive.append(s)
            review.append({'independent_head_id':hi,'source_head':h,'approximate_physical_staff':staff_index,
                'source_unit':unit,'source_filled_head_ink':ink,'independent_stem_candidates':positive,
                'strong_filled_head_and_stem_candidate':bool(ink['accepted']and len(positive)==1),
                'reason':'independent_segmented_head_has_no_emitted_native_pitch_within_point65_staffspace',
                'is_verified_missing_note':False})
        target=out/folder;target.mkdir(parents=True)
        inputs=[source,segfile,ownfile,ROUND/'music-recovery-v1'/folder/'audit.json',Path(page['candidate'])]
        data={'work':work,'page':index,'independent_segmented_heads':len(seg['heads']),
            'native_geometric_head_coverage':covered,'source_recovery_geometric_head_coverage':newly_covered,
            'unowned_head_review_candidates':review,'not_source_note_completeness_proof':True,
            'inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs]}
        (target/'audit.json').write_text(json.dumps(data,indent=2))
        r={'work':work,'page':index,'independent_heads':len(seg['heads']),'native_geometric_coverage':covered,
            'newly_covered':newly_covered,'unowned_review_candidates':len(review),
            'strong_filled_head_and_stem_reviews':sum(r['strong_filled_head_and_stem_candidate']for r in review),
            'audit':str((target/'audit.json').resolve()),'audit_sha256':sha(target/'audit.json')}
        records.append(r)
    result={'pages':records,'pages_scanned':len(records),'independent_heads':sum(r['independent_heads']for r in records),
        'native_geometric_coverage':sum(r['native_geometric_coverage']for r in records),
        'newly_covered':sum(r['newly_covered']for r in records),'unowned_review_candidates':sum(r['unowned_review_candidates']for r in records),
        'strong_filled_head_and_stem_reviews':sum(r['strong_filled_head_and_stem_reviews']for r in records),
        'unowned_candidates_are_not_verified_omissions':True,'matched_heads_are_not_proof_of_pitch_rhythm_or_part_accuracy':True,
        'full_source_completeness_verified':False,'reference_used':False}
    (out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
