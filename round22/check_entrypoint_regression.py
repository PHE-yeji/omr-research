"""Full feature-on entrypoint on the three prior accepted dense source pages."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round22/entrypoint-regression';OUT.mkdir(exist_ok=True);rows=[]
for name in ['op53-page04-feature','op53-page07-feature','op45-feature-regression']:
    old=ROOT/'round19'/name;r=json.loads((old/'manifest.json').read_text())['pages'][0];case=Path(r['case']);masks=case.parent.parent/case.name/'masks';out=OUT/name
    cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt'),'--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--out',str(out)]
    with (OUT/(name+'.log')).open('w')as log:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
    new=json.loads((out/'manifest.json').read_text())['pages'][0];same=Path(r['candidate']).read_bytes()==Path(new['candidate']).read_bytes();row={'case':name,'byte_identical_to_round19':same,'new_attack_clock_proposals':new['source_attack_clock_measures'],'candidate':new['candidate'],'candidate_sha256':new['candidate_sha256']};rows.append(row);print(json.dumps(row),flush=True)
(OUT/'results.json').write_text(json.dumps({'rows':rows,'all_byte_identical':all(r['byte_identical_to_round19']for r in rows)},indent=2));assert all(r['byte_identical_to_round19']for r in rows)
