"""Source transcription stays external to all OCR/lyric export code."""
import argparse
import hashlib
import json
from pathlib import Path
from source_lyric_export import characters

ROOT = Path(__file__).resolve().parents[1]
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def distance(a,b):
    previous = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        current = [i]
        for j,y in enumerate(b,1):
            current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(x!=y)))
        previous = current
    return previous[-1]
def evaluate(folder):
    reference = ROOT/'round72/lyric-text-reference-v1.json'
    results = []
    for r in load(reference)['rows']:
        file = folder/r['work']/f'page-{r["page"]:02}'/'rows.json'
        rows = [v for v in load(file)['rows']if v['staff_index']==r['staff_index']]
        selected = rows[r['verse_index']]
        observed = ''.join(c['text']for c in characters(selected))
        errors = distance(r['text'],observed)
        results.append({**r,'observed':observed,'edit_distance':errors,'exact':r['text']==observed,
                        'row_box':selected['box'],'row_crop':selected['crop']})
    return {'rows':results,'total_reference_characters':sum(len(r['text'])for r in results),
            'total_edits':sum(r['edit_distance']for r in results),
            'exact_rows':sum(r['exact']for r in results),'reference_rows':len(results),
            'reference_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),
            'full_score_lyric_accuracy_verified':False,'blind_test':False}
if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a = ap.parse_args()
    assert not a.out.exists()
    result=evaluate(a.rows)
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
