import argparse,collections,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--group',type=int,required=True);args=ap.parse_args();OUT=ROOT/'round29/entrypoints';OUT.mkdir(exist_ok=True);rows=[]
flags=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--source-beam-pitches','--source-stem-roles','--source-polyphonic-clock','--source-anchor-clock','--source-arpeggios']
record=lambda p:json.loads(p.read_text())['pages'][0]
op62=record(ROOT/'round28/unseen-op62/first-inference/manifest.json');old=record(ROOT/'round28/entrypoints/new-page-on/manifest.json');p14=next(r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())if r['case']=='op53-page-14')
groups={0:[('op62-off',op62,False,0),('op62-on',op62,True,12),('op15-old',old,True,0),('op53p14-off',{'case':p14['source_baseline']},False,0),('op53p14-on',{'case':p14['source_baseline']},True,5)],1:[(name,record(ROOT/'round28/entrypoints'/name/'manifest.json'),True,0)for name in ['op53-page04-feature','op53-page07-feature','op45-feature-regression','nocturne-on','op27-on','op53-page13-on']]}
for name,record,on,expected in groups[args.group]:
    case=Path(record['case']);masks=case.parent.parent/case.name/'masks';out=OUT/name;cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt')]+flags+(['--source-closed-octaves']if on else[])+['--out',str(out)]
    with (OUT/(name+'.log')).open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    new=json.loads((out/'manifest.json').read_text())['pages'][0];assert new['source_closed_octave_changes']==expected,(name,new['source_closed_octave_changes']);after=Path(new['candidate']);before=Path(record['candidate'])if record.get('candidate')else Path(rows[-1]['candidate'])if on else None;same=None
    if before:
        same=before.read_bytes()==after.read_bytes()
        if not expected:assert same,name
        _,aa=analyze(before);_,bb=analyze(after);neutral=lambda ee:[{k:v for k,v in e.items()if k!='octave'}for e in ee];assert neutral(aa)==neutral(bb);assert sum(a['octave']!=b['octave']for a,b in zip(aa,bb))==expected
    rows.append({'case':name,'enabled':on,'candidate':str(after),'before':None if before is None else str(before),'octaves_changed':expected,'byte_identical':same,'all_non_octave_event_fields_preserved':before is not None,'notation_scopes':new['source_closed_octave_notation_scopes'],'xsd_valid':new['xsd_valid']});print(json.dumps(rows[-1]),flush=True);(OUT/f'progress-{args.group}.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(groups[args.group])},indent=2))
(OUT/f'results-{args.group}.json').write_text(json.dumps({'rows':rows,'all_expected_only':True,'completed':len(rows)},indent=2))
