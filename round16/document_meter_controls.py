"""Integration counterfactuals retain stale model tokens/XML across pages."""
import copy,hashlib,json,shutil,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_meter_context import run,validate_sources
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'round16/document-meter-controls');args=ap.parse_args()
OUT=args.out;OUT.mkdir(exist_ok=True)
pages=json.loads((ROOT/'round16/op27-document-pages.json').read_text());base=Path(pages[0]['case']);g=json.loads((ROOT/'round16/op27-meter-first.json').read_text())['accepted'][0]
results=[]
def record(name,expected,actual):
    row={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'reference_used':False};results.append(row)
    (OUT/'results.json').write_text(json.dumps({'results':results,'all_pass':all(r['pass']for r in results)},indent=2));print(json.dumps(row),flush=True)
files=[ROOT/'rhythm/source_meter_context.py',ROOT/'rhythm/source_meter_glyphs.py',ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
folder=OUT/'erased-numerator-case';folder.mkdir(exist_ok=True)
for name in ['tokens.json','segmentation.json','source.musicxml']:shutil.copy2(base/name,folder/name)
im=cv2.imread(str(base/'source.png'),0);x,y,w,h=g['upper']['box'];im[y-1:y+h+2,x-1:x+w+2]=255;cv2.imwrite(str(folder/'source.png'),im)
changed=copy.deepcopy(pages);changed[0]['case']=str(folder)
r=run(changed,OUT/'erased-numerator-output')
record('erase-actual-numerator-prevents-cross-page-repair',0,sum(len(p['changes'])for p in r['pages']))
record('erase-numerator-preserves-old-model-tokens',True,(folder/'tokens.json').read_bytes()==(base/'tokens.json').read_bytes())
record('erase-numerator-leaves-no-inferred-context',True,all(p['context'] is None for p in r['pages']))
# Missing source pages cannot be treated as uninterrupted context.
try:run([pages[0],pages[-1]],OUT/'missing-pages');rejected=False
except AssertionError:rejected=True
record('missing-middle-pages-refuses-inheritance',True,rejected)
# The inherited meter is never allowed to silently retime a page.
short=OUT/'different-meter-length.musicxml';import xml.etree.ElementTree as ET
root=ET.parse(pages[1]['candidate']).getroot();root.find('part/measure/attributes/time/beats').text='4';ET.ElementTree(root).write(short,encoding='utf-8',xml_declaration=True)
different=copy.deepcopy(pages[:2]);different[1]['candidate']=str(short);r=run(different,OUT/'different-length-output')
record('different-quarter-length-refuses-replacement',0,len(r['pages'][1]['changes']))
record('different-quarter-length-requires-rhythm-review',True,'different_meter_length_requires_rhythm_reconstruction' in r['pages'][1]['review'])
record('real-complete-document-identities-validated',True,validate_sources(pages)['source_page_identities_verified'])
try:validate_sources(changed);rejected=False
except (AssertionError,FileNotFoundError):rejected=True
record('altered-unbound-source-page-rejected-by-public-validation',True,rejected)
try:validate_sources([pages[0],pages[-1]]);rejected=False
except AssertionError:rejected=True
record('document-validation-rejects-omitted-pages',True,rejected)
# A later-system model token at the same x as the initial signature is not
# evidence of the initial meter. Keep the actual page pixels unchanged.
case=OUT/'later-meter-token';case.mkdir(exist_ok=True)
for name in ['source.png','segmentation.json','source.musicxml']:shutil.copy2(base/name,case/name)
tokens=json.loads((base/'tokens.json').read_text());t=next(t for v in tokens for t in v if t['rhythm'].startswith('timeSignature'));t['image_coordinates'][1]+=500
(case/'tokens.json').write_text(json.dumps(tokens));later=copy.deepcopy(pages[:1]);later[0]['case']=str(case)
r=run(later,OUT/'later-meter-token-output')
record('later-system-token-at-same-x-blocks-initial-meter-association',None,r['pages'][0]['context'])
record('source-code-frozen-through-controls',True,all(hashlib.sha256(Path(p['path']).read_bytes()).hexdigest()==p['sha256']for p in frozen))
