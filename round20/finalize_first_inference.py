"""Record completed unchanged first run before acquiring evaluation XML."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round20/new-work'
frozen=json.loads((out/'frozen-before-new-work.json').read_text());changes=[r for r in frozen if hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()!=r['sha256']];assert not changes,changes
manifest=json.loads((ROOT/'round20/first-inference/manifest.json').read_text());candidate=Path(manifest['pages'][0]['candidate']);assert candidate.is_file()
result={'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozen_files':len(frozen),'all_frozen_files_unchanged':True,
 'candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'source_selected_before_acquisition':'last PDF page','selected_page':4,
 'reference_acquired_before_completion':False,'first_page_output':manifest['pages'][0],'general_goal_complete':False}
(out/'first-inference-frozen-result.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='first_page_output'},indent=2))
