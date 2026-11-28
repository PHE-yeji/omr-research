import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'rhythm'));from PIL import Image
OUT=ROOT/'round31';OUT.mkdir(exist_ok=True);RUN=ROOT/'round29/unseen-op55no2/first-inference';image=Image.open(RUN/'baseline/page-05/source.png')
for name,box in [('source59',(1290,370,2360,970)),('source60',(200,1020,1180,1640)),('source61',(1180,1020,2110,1640))]:image.crop(box).save(OUT/(name+'.png'))
rows=json.loads((ROOT/'round30/source-notes.json').read_text());groups=json.loads((RUN/'page-05/source-attack-clock-plan.json').read_text())['source_beams'];lines=[]
for mi in [2,3,4]:
    lines.append('SOURCE MEASURE '+str(mi+57))
    for r in rows:
        if r['measure']!=mi:continue
        a=r['assignment'];v=r['source_value'];lines.append(str([r['ordinal'],r['staff'],r['voice'],r['step']+str(r['alter'])+':'+str(r['octave']),r['onset'],r['duration'],r['type'],r['dots'],r['token_position'],[round(x,1)for x in r['token_xy']]if r['token_xy']else None,None if a is None else[a['head_id'],[round(x,1)for x in a['head']['center']],a['assignment_ambiguous'],a['reading_order_conflict']],None if v is None else[v['type'],v['dots'],v['up'],v['beam_level']]]))
    lines.append('GROUPS')
    for g in groups:
        if g['context'][1]!=mi:continue
        lines.append(str([g['beam_id'],g['context'][:5],[a['level']for a in g['attacks']],[[h['head_id'],h['note_ordinal']]for a in g['attacks']for h in a['heads']]]))
(OUT/'source-diagnostics.txt').write_text('\n'.join(lines));print('\n'.join(lines))
