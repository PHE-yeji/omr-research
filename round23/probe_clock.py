"""Trace actual rejection stages, without feeding evaluation notes into plan."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_mixed_attack_clock import plan
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round22/runner-page04/page-04';OUT=ROOT/'round23';OUT.mkdir(exist_ok=True);g=json.loads((CACHE/'source-attack-clock-plan.json').read_text());s=g['local_chord_segmentation'];b=g['local_beams'];sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];states=[];last={}
def observer(frame,event,arg):
    if frame.f_code.co_name=='plan'and frame.f_code.co_filename.endswith('source_mixed_attack_clock.py')and frame.f_locals.get('mi')==8 and event=='line':
        loc=frame.f_locals;sig=(loc.get('valid'),len(loc.get('units',[])),len(loc.get('covered',[])),len(loc.get('explicit',[])),len(loc.get('scheduled',[])),len(loc.get('pending',[])))
        if last.get('signature')!=sig:
            row={'line':frame.f_lineno,'state':sig};print(row,flush=True);states.append(row);last['signature']=sig
            if loc.get('valid')is False:
                print('failed at',{'note':None if not loc.get('n')else loc['n'].get('token',{}).get('token_index'),'flag_proof':loc.get('proof'),'digit':loc.get('d')},flush=True)
    return observer
sys.settrace(observer);p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');sys.settrace(None);(OUT/'clock-probe-plan.json').write_text(json.dumps(p,indent=2));(OUT/'clock-trace.json').write_text(json.dumps(states,indent=2));print('proposals',[(v['measure'],v['output_roles'])for v in p['proposals']])
