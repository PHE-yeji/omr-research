"""Missing source evidence or a forged plan cannot move an onset."""
import copy
import json
from pathlib import Path
import cv2
from source_crossstaff_clock import plan
from crossstaff_clock_export import apply

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round74/clock-proof-guards-v1';OUT.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/jiewo/page-04'
candidate=ROOT/'round73/copisteria-lyric-candidates-v2/jiewo/page-04/candidate.musicxml'
seg=ROOT/'round72/homr-first-v1/jiewo/page-04/segmentation.json'
p=plan(case,candidate,seg)
positive=next(r for r in p['proposals']if r['measure']==3)
head=positive['rows'][3]['source_head'];x,y=head['center']
u=positive['source_beams'][0]['source_rail_and_contacts']['complete_rail_proof']['actual_rails'][0]['unit']
checks=[]
gray=cv2.imread(str(case/'source.png'),0);erased=gray.copy()
erased[round(y-.7*u):round(y+.7*u),round(x-1.1*u):round(x+1.1*u)]=255
q=plan(case,candidate,seg,gray=erased)
checks.append({'name':'erased-source-head-withholds-its-complete-bar',
               'passed':not any(r['measure']==3 for r in q['proposals'])})

source=json.loads(seg.read_text());source['heads'].append(copy.deepcopy(head))
dup=OUT/'ambiguous-segmentation.json';dup.write_text(json.dumps(source))
q=plan(case,candidate,dup)
checks.append({'name':'two-head-owners-withhold-complete-bar',
               'passed':not any(r['measure']==3 for r in q['proposals'])})

forged=copy.deepcopy(p);forged['proposals'][0]['rows'][0]['onset']='1/4'
try:
    apply(forged,candidate,OUT/'forged.musicxml');rejected=False
except AssertionError:rejected=True
checks.append({'name':'edited-plan-is-rejected-before-output',
               'passed':rejected and not(OUT/'forged.musicxml').exists()})

before=candidate.read_bytes()
valid=OUT/'candidate.musicxml';audit=apply(p,candidate,valid)
checks.append({'name':'real-source-and-input-document-unchanged',
               'passed':candidate.read_bytes()==before and bool(audit['accepted_bars'])})
result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
assert result['all_passed']
