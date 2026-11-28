import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round24/entrypoint-regression';OUT.mkdir(exist_ok=True);rows=[]
flags=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock']
for name in['op53-page04-feature','op53-page07-feature','op45-feature-regression']:
    record=json.loads((ROOT/'round23/entrypoint-regression'/name/'manifest.json').read_text())['pages'][0];case=Path(record['case']);masks=case.parent.parent/case.name/'masks';out=OUT/name;cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt')]+flags+['--source-beam-pitches','--out',str(out)]
    with (OUT/(name+'.log')).open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    new=json.loads((out/'manifest.json').read_text())['pages'][0];same=Path(record['candidate']).read_bytes()==Path(new['candidate']).read_bytes();row={'case':name,'byte_identical_to_round23':same,'beam_pitch_changes':new['source_beam_pitch_changes'],'candidate':new['candidate']};rows.append(row);print(json.dumps(row),flush=True)
for name in['nocturne','op27']:
    record=next(r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())if r['case']==name);case=Path(record['source_baseline']);masks=case.parent.parent/case.name/'masks';result={}
    for mode,extra in[('off',[]),('on',['--source-beam-pitches'])]:
        out=OUT/(name+'-'+mode);cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt')]+flags+extra+['--out',str(out)]
        with (OUT/(name+'-'+mode+'.log')).open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
        result[mode]=json.loads((out/'manifest.json').read_text())['pages'][0]
    audit=json.loads((Path(result['on']['candidate']).parent/'source-beam-pitches-audit.json').read_text());row={'case':name,'controlled_off_candidate':result['off']['candidate'],'candidate':result['on']['candidate'],'beam_pitch_changes':result['on']['source_beam_pitch_changes'],'applied':[{'measure':p['measure'],'from':p['old_pitch'],'to':[p['new_step'],p['new_alter'],p['new_octave']]}for p in audit['changes']]};rows.append(row);print(json.dumps(row),flush=True)
(OUT/'results.json').write_text(json.dumps({'rows':rows,'three_prior_outputs_byte_identical':all(r['byte_identical_to_round23']for r in rows[:3]),'two_other_actual_entrypoints_executed':True},indent=2));assert all(r['byte_identical_to_round23']for r in rows[:3])
