import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round27/entrypoints';OUT.mkdir(exist_ok=True);rows=[]
flags=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--source-beam-pitches','--source-stem-roles','--source-polyphonic-clock']
jobs=[('new-page-off',ROOT/'round26/entrypoints/new-page-on/manifest.json',False),('new-page-on',ROOT/'round26/entrypoints/new-page-on/manifest.json',True)]
for name in ['op53-page04-feature','op53-page07-feature','op45-feature-regression','nocturne-on','op27-on']:jobs.append((name,ROOT/'round26/entrypoints'/name/'manifest.json',True))
for name,path,enabled in jobs:
    record=json.loads(path.read_text())['pages'][0];case=Path(record['case']);masks=case.parent.parent/case.name/'masks';out=OUT/name;cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt')]+flags+(['--source-anchor-clock']if enabled else[])+['--out',str(out)]
    with (OUT/(name+'.log')).open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    new=json.loads((out/'manifest.json').read_text())['pages'][0];same=Path(new['candidate']).read_bytes()==Path(record['candidate']).read_bytes();count=1 if name=='new-page-on'else 0;assert new['source_anchor_clock_changes']==count
    if not count:assert same,name
    row={'case':name,'source_anchor_clock_enabled':enabled,'previous_candidate':record['candidate'],'candidate':new['candidate'],'byte_identical_to_round26':same,'anchor_clock_changes':new['source_anchor_clock_changes'],'xsd_valid':new['xsd_valid']};rows.append(row);print(json.dumps(row),flush=True);(OUT/'progress.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(jobs)},indent=2))
(OUT/'results.json').write_text(json.dumps({'rows':rows,'all_expected_changes_only':True,'five_other_pages_byte_identical':all(r['byte_identical_to_round26']for r in rows[2:]),'feature_off_new_page_byte_identical':rows[0]['byte_identical_to_round26']},indent=2))
