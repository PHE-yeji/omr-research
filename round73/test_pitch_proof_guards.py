"""Counterexamples prevent guessed pitches when an independent proof is absent."""
import copy
import hashlib
import json
from pathlib import Path
import cv2
from source_pitch_outliers import propose

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round73/pitch-proof-guards-v1';OUT.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/jiewo/page-06'
segpath=ROOT/'round72/homr-first-v1/jiewo/page-06/segmentation.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={str(p):sha(p)for p in [case/'source.png',segpath]}
baseline=propose(case,segpath)
proof=next(c for c in baseline['changes']if c['source_staff']==5)
symbol=proof['symbol_index'];head=proof['head'];x,y=head['center']
checks=[{'name':'intact-source-proposes-specific-position-correction',
         'passed':any(c['symbol_index']==symbol for c in baseline['changes'])}]

gray=cv2.imread(str(case/'source.png'),0)
erased=gray.copy();u=proof['local_source_clef']['unit']
erased[round(y-.65*u):round(y+.65*u),round(x-1.1*u):round(x+1.1*u)]=255
p=propose(case,segpath,gray=erased)
checks.append({'name':'target-head-erased-withholds-that-note',
               'passed':not any(c['symbol_index']==symbol for c in p['changes'])})

seg=json.loads(segpath.read_text());ambiguous=copy.deepcopy(seg)
ambiguous['heads'].append(copy.deepcopy(head))
target=OUT/'ambiguous-segmentation.json';target.write_text(json.dumps(ambiguous))
p=propose(case,target)
checks.append({'name':'two-independent-head-owners-withhold-that-note',
               'passed':not any(c['symbol_index']==symbol for c in p['changes'])})

missing=copy.deepcopy(seg);missing['heads']=[h for i,h in enumerate(seg['heads'])if i!=proof['independent_head_id']]
target=OUT/'missing-head-segmentation.json';target.write_text(json.dumps(missing))
p=propose(case,target)
checks.append({'name':'no-independent-head-withholds-that-note',
               'passed':not any(c['symbol_index']==symbol for c in p['changes'])})

assert all(sha(p)==digest for p,digest in before.items())
result={'checks':checks,'all_passed':all(c['passed']for c in checks),
        'real_input_files_unchanged':True,'counterexamples_generated_in_memory_or_separate_files':True,
        'whole_score_accuracy_verified':False}
(OUT/'results.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2));assert result['all_passed']
