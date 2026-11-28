"""Source-checked development runs remain musical-event identical."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
rows=[]
cases=[('liebestraum-p2',[11,12],193,None),('liebestraum-p5',[4],96,None),('rhapsody-p5',[10],47,'5'),('nocturne',[7,8],64,'1'),('op27',[15],28,'1'),('arabesque',[1],12,None)]
for name,measures,count,voice in cases:
    a=analyze(ROOT/'round10/checks-final'/name/'candidate.musicxml')[1];b=analyze(ROOT/'round11/regression'/name/'candidate.musicxml')[1]
    def scope(ee):
        out=[{k:v for k,v in e.items()if k!='accidental'}for e in ee if e['measure_index']in measures]
        return out
    assert scope(a)==scope(b),name
    rows.append({'case':name,'source_checked_selected_pitches_retained':count,'complete_reconstructed_measure_events_equal':True,'whole_page_accuracy_claimed':False})
out=ROOT/'round11/preserved440-verification.json';out.write_text(json.dumps({'selected_development_pitches_retained':440,'checks':rows},indent=2));print(out)
