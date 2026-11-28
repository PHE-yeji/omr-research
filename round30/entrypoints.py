import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--group',type=int,required=True);args=ap.parse_args();OUT=ROOT/'round30/entrypoints';OUT.mkdir(exist_ok=True);load=lambda p:json.loads(p.read_text());record=lambda p:load(ROOT/p)['pages'][0]
flags=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--source-beam-pitches','--source-stem-roles','--source-polyphonic-clock','--source-anchor-clock','--source-arpeggios','--source-closed-octaves']
op55=record('round29/unseen-op55no2/first-inference/manifest.json')
groups={0:[('op55-off',op55,False),('op55-on',op55,True)],1:[('op62',record('round29/entrypoints-final/op62-on/manifest.json'),True),('op15',record('round29/entrypoints-final/op15-old/manifest.json'),True),('op53p4',record('round29/entrypoints/op53-page04-feature/manifest.json'),True)]};rows=[]
for name,r,enabled in groups[args.group]:
    case=Path(r['case']);masks=case.parent.parent/case.name/'masks';out=OUT/name;cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt')]+flags+(['--source-numbered-clock']if enabled else[])+['--out',str(out)]
    with (OUT/(name+'.log')).open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    new=load(out/'manifest.json')['pages'][0];candidate=Path(new['candidate']);expected=ROOT/'round30/op55-development.musicxml'if name=='op55-on'else Path(r['candidate']);assert candidate.read_bytes()==expected.read_bytes(),name
    rows.append({'case':name,'enabled':enabled,'candidate':str(candidate),'expected':str(expected),'byte_identical_to_expected':True,'source_numbered_clock_measures':new['source_numbered_clock_measures'],'xsd_valid':new['xsd_valid']});(OUT/f'results-{args.group}.json').write_text(json.dumps({'completed':len(rows),'total':len(groups[args.group]),'rows':rows},indent=2));print(json.dumps(rows[-1]),flush=True)
