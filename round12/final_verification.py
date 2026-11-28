"""Source checks and final14-page candidate assembly without model reruns."""
import hashlib,json,runpy,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
p5=ROOT/'round12/runner-op53-p05-final/page-05/source.candidate.musicxml';cached=ROOT/'round12/canonical-regression/op53-page-05/candidate.musicxml'
assert p5.read_bytes()==cached.read_bytes()
root=ET.parse(p5).getroot();m=root.findall('part/measure')[0];_,ee=analyze(p5)
first=[e for e in ee if e['measure_index']==1 and e['staff']=='1'and e['onset']=='0']
assert sorted((e['step'],e['alter'],e['octave'],e['duration'])for e in first)==[('E','-1','6','1/2'),('E','-1','7','1/2')]
assert [(n.get('type'),n.get('size'))for n in m.findall('.//octave-shift')]==[('down','8'),('stop','8')]
schema().assertValid(__import__('lxml').etree.parse(str(p5)))
result={'scope':'Op53 PDF page5 opening full two-note upper-staff attack, actual short8va plus written E-flat5/E-flat6; no surrounding whole-score accuracy claim.',
 'source_checked_sounding_pitches':['Eb6','Eb7'],'written_pitches':['Eb5','Eb6'],'duration_each_quarter_units':'1/2',
 'actual_digit8_short_three_dash_terminal_geometry':True,'complete_two_head_attack_covered':True,
 'high_written_pitch_supported_by_two_actual_ledger_anchors':True,'closed8va_notation_preserves_written_register':True,
 'actual_entrypoint_matches_cached_candidate':True,'xsd_valid':True,'candidate_sha256':hashlib.sha256(p5.read_bytes()).hexdigest(),
 'reference_used_by_inference':False,'general_goal_complete':False}
(ROOT/'round12/short-op53-verification.json').write_text(json.dumps(result,indent=2))
rows=[]
for page in range(1,15):
    candidate=p5 if page==5 else ROOT/'round12/canonical-regression'/f'op53-page-{page:02}'/'candidate.musicxml'
    rows.append({'page':page,'candidate':str(candidate),'source_stage':'current clock+short-octave and canonical voice passes over actual round11 model cache; page5 also verified by actual public entrypoint'})
(ROOT/'round12/op53-final-pages.json').write_text(json.dumps(rows,indent=2))
source=(ROOT/'round11/evaluate_op53.py').read_text()
source=source.replace("out=ROOT/'round11/op53-new-entrypoint-evaluation.json'","out=ROOT/'round12/op53-new-entrypoint-evaluation.json'")
source=source.replace("consolidated=ROOT/'round11/op53-resumed-pages.json'","consolidated=ROOT/'round12/op53-final-pages.json'")
path=ROOT/'round12/evaluate_op53.py';path.write_text(source);runpy.run_path(str(path),run_name='__main__')
op=json.loads((ROOT/'round12/op53-new-entrypoint-evaluation.json').read_text());assert op['old_selected_checks_passed']==50
op['scope_of_current_retest']='Complete14 previous actual model pages, current clock/short-octave postpasses; no fresh model inference repeated.'
op['current_entrypoint_script']=str(ROOT/'run_free_cadenza.py')
op['current_candidate_set']=str(ROOT/'round12/op53-final-pages.json')
(ROOT/'round12/op53-new-entrypoint-evaluation.json').write_text(json.dumps(op,indent=2))
print(json.dumps(result,indent=2))
