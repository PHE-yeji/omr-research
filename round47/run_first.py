"""Run every page with frozen production before acquiring the reference."""
import copy,datetime,hashlib,json,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round47';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(OUT/'frozen-before-acquisition.json');assert all(sha(r['path'])==r['sha256']for r in frozen);source=load(OUT/'source.json');assert not source['reference_acquired'];assert sha(source['pdf'])==source['sha256'];cmd=load(ROOT/'round45/full-command.json');cmd[cmd.index('--pdf')+1]=source['pdf'];cmd[cmd.index('--out')+1]=str(OUT/'first-inference');(OUT/'first-command.json').write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,check=True);assert all(sha(r['path'])==r['sha256']for r in frozen);manifest=load(OUT/'first-inference/manifest.json');assert len(manifest['pages'])==source['pages'];rows=[];root=None;part=None;i=0
for r in manifest['pages']:
    path=Path(r['candidate']);rows.append({'candidate':str(path),'sha256':sha(path)})
    if root is None:root=ET.parse(path).getroot();part=root.find('part');part[:]=[]
    for m in ET.parse(path).findall('part/measure'):
        i+=1;n=copy.deepcopy(m);n.set('number',str(i));part.append(n)
target=OUT/'sealed-first-assembled.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);(OUT/'first-seal.json').write_text(json.dumps({'sealed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stack_entries':len(frozen),'all_stack_hashes_unchanged':True,'all_original_pages_inferred':len(rows),'pages':rows,'candidate':str(target),'candidate_sha256':sha(target),'reference_acquired_before_seal':False,'no_tuning_after_work_selection':True},indent=2));print('Sealed entire first inference before reference acquisition.')
