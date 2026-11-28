import json,sys,linecache
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
import source_body_clock
m=json.loads((ROOT/'round55/actual-complete-schumann-v2/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;records=[]
def trace(frame,event,arg):
    if event=='line'and frame.f_code.co_filename==source_body_clock.__file__ and frame.f_code.co_name=='plan':
        d=frame.f_locals;mi=d.get('mi');text=linecache.getline(source_body_clock.__file__,frame.f_lineno).strip()
        if mi in [6,10]and('continue'in text or 'proposals.append'in text):
            records.append({'measure':mi,'line':frame.f_lineno,'code':text,'valid':d.get('valid'),'models':len(d.get('models',[])),'rows':len(d.get('rows',[])),'binding':len(d.get('binding',{})),'owned':d.get('owned'),'residual':d.get('residual'),'keys':len(d.get('keys',[])),'missing':[r['id']for r in d.get('missing',[])],'row':None if not isinstance(d.get('r'),dict)else{k:d['r'].get(k)for k in ['id','step','octave','onset','voice']},'absent':None if d.get('absent')is None else d['absent']['accepted']})
    return trace
sys.settrace(trace);p=source_body_clock.plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',Path(row['candidate_before_document_context']));sys.settrace(None);(ROOT/'round56/clock-trace.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-35:],indent=2))
