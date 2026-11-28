"""Full local Audiveris book comparison with legacy Chinese OCR resources."""
import hashlib
import json
import os
import subprocess
import time
import traceback
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'round72/audiveris-chinese-first-v1'
OUT.mkdir(exist_ok=False)
launcher = Path('F:/workspace/audiveris/app/build/install/app/bin/Audiveris.bat')
jar = launcher.parents[1]/'lib/audiveris.jar'
env = dict(os.environ, JAVA_HOME='F:/workspace/.tools/jdk-25.0.5+8',
           TESSDATA_PREFIX=str(ROOT/'round72/tessdata'), JAVA_OPTS='-Xmx6g -Djava.awt.headless=true')
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen = [{'path':str(p),'sha256':sha(p)} for p in [launcher,jar,*sorted((ROOT/'round72/tessdata').glob('*.traineddata')),Path(__file__).resolve()]]
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
rows = []
for work in json.loads((ROOT/'round72/source-inventory.json').read_text(encoding='utf-8'))['works']:
    folder = OUT/work['slug']
    folder.mkdir()
    command = [str(launcher),'-batch','-transcribe','-export','-save',
               '-constant','org.audiveris.omr.text.Language.defaultSpecification=chi_sim+eng',
               '-output',str(folder),'--',work['local_copy']]
    row = {'work':work['slug'],'expected_source_pages':len(work['pages']), 'command':command,
           'input_sha256':sha(work['local_copy']), 'perfect_accuracy_verified':False}
    (folder/'command.json').write_text(json.dumps(command,indent=2))
    started = time.perf_counter()
    with (folder/'run.log').open('w',encoding='utf-8') as log:
        try:
            row['exit_code'] = subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,cwd=ROOT).returncode
        except Exception:
            row['failure'] = traceback.format_exc()
    scores = []
    for f in folder.rglob('*.mxl'):
        with zipfile.ZipFile(f) as z:
            container = ET.fromstring(z.read('META-INF/container.xml'))
            roots = [x.get('full-path') for x in container.iter() if x.tag.endswith('rootfile')]
            tree = ET.fromstring(z.read(roots[0]))
        lyrics = tree.findall('.//lyric')
        scores.append({'path':str(f),'sha256':sha(f),'parts':len(tree.findall('part')),
                       'part_measures':[len(p.findall('measure')) for p in tree.findall('part')],
                       'pitched':len(tree.findall('.//note/pitch')),
                       'lyrics':len(lyrics),
                       'lyric_text':''.join(x.text or '' for l in lyrics for x in l.findall('text')),
                       'lyrics_accuracy_verified':False})
    row.update(scores=scores, seconds=round(time.perf_counter()-started,2))
    assert all(sha(r['path'])==r['sha256'] for r in frozen)
    rows.append(row)
    (OUT/'progress.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in row.items() if k not in ['command','scores','failure']}),flush=True)
assert len(rows)==4
(OUT/'results.json').write_text(json.dumps({'works':rows,'all_frozen_inputs_unchanged':True,
                                           'general_goal_complete':False},ensure_ascii=False,indent=2),encoding='utf-8')
