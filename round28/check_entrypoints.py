"""Complete feature-on entrypoints including two independently reviewed pages."""
import collections,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
OUT=ROOT/'round28/entrypoints';OUT.mkdir(exist_ok=True);rows=[]
flags=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--source-beam-pitches','--source-stem-roles','--source-polyphonic-clock','--source-anchor-clock']
prior={name:json.loads((ROOT/'round27/entrypoints'/name/'manifest.json').read_text())['pages'][0]for name in ['new-page-on','op53-page04-feature','op53-page07-feature','op45-feature-regression','nocturne-on','op27-on']}
old=next(r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())if r['case']=='op53-page-13');prior['op53-page13-feature']={'case':old['source_baseline']}
jobs=[('new-page-off',prior['new-page-on'],False),('new-page-on',prior['new-page-on'],True)]+[(name,prior[name],True)for name in ['op53-page04-feature','op53-page07-feature','op45-feature-regression','nocturne-on','op27-on']]+[('op53-page13-off',prior['op53-page13-feature'],False),('op53-page13-on',prior['op53-page13-feature'],True)]
def normalized_without_arpeggio(root):
    for parent in root.iter():
        for child in list(parent):
            if child.tag=='arpeggiate':parent.remove(child)
    for parent in root.iter():
        for child in list(parent):
            if child.tag=='notations'and not len(child):parent.remove(child)
    for node in root.iter():node.tail=None;node.text=node.text.strip()if node.text and node.text.strip()else None
    return ET.tostring(root)
for name,record,on in jobs:
    case=Path(record['case']);masks=case.parent.parent/case.name/'masks';out=OUT/name;cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--masks',str(masks),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt')]+flags+(['--source-arpeggios']if on else[])+['--out',str(out)]
    with (OUT/(name+'.log')).open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    new=json.loads((out/'manifest.json').read_text())['pages'][0];after=Path(new['candidate']);expected=2 if name in ['new-page-on','op53-page07-feature','op53-page13-on']else 0;assert new['source_arpeggio_members_added']==expected,(name,new['source_arpeggio_members_added'])
    before=Path(record['candidate'])if record.get('candidate')else Path(rows[-1]['candidate'])if on else None
    same=None;only=None
    if before:
        same=before.read_bytes()==after.read_bytes();_,aa=analyze(before);_,bb=analyze(after);assert aa==bb,'Arpeggio annotation changed musical event fields'
        ra,rb=ET.parse(before).getroot(),ET.parse(after).getroot();delta=len(rb.findall('.//arpeggiate'))-len(ra.findall('.//arpeggiate'));assert delta==expected
        only=normalized_without_arpeggio(ra)==normalized_without_arpeggio(rb);assert only
        if not expected:assert same
    row={'case':name,'enabled':on,'candidate':str(after),'before':None if before is None else str(before),'members_added':expected,'byte_identical':same,'only_expected_arpeggio_xml_changes':only,'all_event_fields_preserved':before is not None,'xsd_valid':new['xsd_valid']};rows.append(row);print(json.dumps(row),flush=True);(OUT/'progress.json').write_text(json.dumps({'rows':rows,'completed':len(rows),'total':len(jobs)},indent=2))
(OUT/'results.json').write_text(json.dumps({'rows':rows,'complete_runs':9,'all_expected_changes_only':True,'current_other_score_note_corrections_preserved':True},indent=2))
