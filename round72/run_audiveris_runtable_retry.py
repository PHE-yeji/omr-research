"""Rerun the original six-page book with only the empty-run-table source fix."""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from xml_events import analyze

ROOT = Path(__file__).resolve().parents[1]
TREE = Path('C:/Users/Admin/.codex/worktrees/omr-crossstaff-pr1073/audiveris')
OUT = ROOT/'round72/audiveris-runtable-retry-v1'
OUT.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
files = [TREE/'app/build/install/app/lib/audiveris.jar',
         TREE/'app/src/main/java/org/audiveris/omr/run/RunTable.java',
         TREE/'app/src/test/java/org/audiveris/omr/run/RunTableEmptyRoundTripTest.java',
         ROOT/'round72/inputs/yingshanhong.pdf', ROOT/'round72/tessdata/chi_sim.traineddata']
frozen = [{'path': str(p), 'sha256': sha(p)}for p in files]
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen, indent=2))
cmd = [str(TREE/'app/build/install/app/bin/Audiveris.bat'), '-batch', '-transcribe',
       '-export', '-save', '-constant',
       'org.audiveris.omr.text.Language.defaultSpecification=chi_sim+eng',
       '-output', str(OUT), '--', str(ROOT/'round72/inputs/yingshanhong.pdf')]
(OUT/'command.json').write_text(json.dumps(cmd, indent=2))
env = os.environ.copy()
env.update(JAVA_HOME='F:/workspace/.tools/jdk-25.0.5+8',
           TESSDATA_PREFIX=str(ROOT/'round72/tessdata'),
           JAVA_OPTS='-Xmx6g -Djava.awt.headless=true')
start = time.perf_counter()
with (OUT/'run.log').open('w', encoding='utf-8')as log:
    result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, check=False)
scores = [{'path': str(p), 'sha256': sha(p), 'structure': analyze(p)[0]}
          for p in OUT.rglob('*.mxl')]
assert all(sha(p['path']) == p['sha256'] for p in frozen)
summary = {'exit_code': result.returncode, 'seconds': round(time.perf_counter()-start,2),
           'scores': scores, 'inputs_unchanged': True,
           'recognition_accuracy_verified': False, 'whole_score_perfect_support_verified': False}
(OUT/'results.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
