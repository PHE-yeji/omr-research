"""Different intervening source pitch prevents native false tie MIDI loss."""
import argparse
import json
from pathlib import Path
import cv2
from source_restored_slur import plan,export,ROOT,load
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/chishui/page-01';file=ROOT/'round79/final-candidates-v1/chishui/page-01/candidate.musicxml';recovery=load(ROOT/'round79/music-recovery-v1/chishui/page-01/audit.json')
found=plan(case,file,recovery);checks=[{'name':'actual-three-note-source-arc-reclassifies-native-tie','passed':len(found)==1}]
gray=cv2.imread(str(case/'source.png'),0);g=found[0]['source_arc']['actual_arc']['source_box'];gray[g[1]:g[1]+g[3],g[0]:g[0]+g[2]]=255
checks.append({'name':'erased-source-arc-cannot-reclassify-tie','passed':not plan(case,file,recovery,gray=gray)})
changed=json.loads(json.dumps(recovery));changed['insertions']=[]
checks.append({'name':'no-recovered-intervening-note-leaves-ties-alone','passed':not plan(case,file,changed)})
r=export('chishui',1,a.out/'export');checks.append({'name':'only-proved-notation-edits-restorable','passed':r['reverse_restoration_exact']})
result={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
