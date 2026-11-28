"""Four previously known source lyric rows, not an unseen accuracy benchmark."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import cv2
import numpy as np
from source_lyric_spacing import compact,recognize_row

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round72'))
from source_lyric_export import characters
from evaluate_lyric_text_controls import distance

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    reference=load(ROOT/'round75/lyric-text-reference-v2.json')
    records=[]
    for c in reference['rows']:
        work,page=c['work'],c['page']
        rows=load(ROOT/f'round72/lyric-rows-v4/{work}/page-{page:02}/rows.json')['rows']
        row=[r for r in rows if r['staff_index']==c['staff_index']][c['verse_index']]
        result=recognize_row(ROOT/f'round72/pages/{work}/page-{page:02}/source.png',row,a.out/work)
        old=''.join(v['text']for v in characters(row));new=''.join(v['text']for v in characters(result))
        records.append({**c,'old':old,'new':new,'old_edits':distance(c['text'],old),
            'new_edits':distance(c['text'],new),'exact':new==c['text'],'spacing_view':result['spacing_view']})
    # All source columns with ink must survive and roundtrip exactly.
    sample=np.full((37,300),255,np.uint8);sample[10:25,15:36]=40;sample[18,140:174]=0
    sample[2,225]=254
    packed,columns=compact(sample)
    kept=set(columns.tolist());ink=set(np.flatnonzero(np.any(sample<255,axis=0)).tolist())
    checks=[{'name':'all_nonwhite_source_columns_preserved','passed':ink<=kept},
        {'name':'every_retained_pixel_is_exact','passed':np.array_equal(packed,sample[:,columns])},
        {'name':'removed_pixels_are_pure_white','passed':bool(np.all(sample[:,[i for i in range(300)if i not in kept]]==255))},
        {'name':'real_wide_spaced_one_found','passed':'借我一场秋'in records[-1]['new']}]
    result={'rows':records,'checks':checks,'all_passed':all(c['passed']for c in checks),
        'old_edits':sum(r['old_edits']for r in records),'new_edits':sum(r['new_edits']for r in records),
        'exact_rows':sum(r['exact']for r in records),'reference_characters':sum(len(r['text'])for r in records),
        'reference_sha256':sha(ROOT/'round75/lyric-text-reference-v2.json'),
        'development_not_blind':True,'full_lyric_accuracy_verified':False}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
