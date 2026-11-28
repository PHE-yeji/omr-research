"""Full-image translation retains source groups and principal skeleton."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from unmeasured_ornaments import plan
OUT=ROOT/'round19/translation-control';OUT.mkdir(exist_ok=True)
c=ROOT/'round18/op27-full-entry/baseline/page-05';s=json.loads((ROOT/'round19/mask-cores-v1/segmentation.json').read_text());g=json.loads((ROOT/'round19/geometry-v1/source-events.json').read_text());b=json.loads((ROOT/'round19/geometry-v1/beam-graph.json').read_text());tt=json.loads((c/'tokens.json').read_text())
original=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,g)
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
dx,dy=37,23;im=cv2.copyMakeBorder(cv2.imread(str(c/'source.png'),0),dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);cv2.imwrite(str(OUT/'source.png'),im)
for voice in tt:
    for t in voice:
        if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
(OUT/'tokens.json').write_text(json.dumps(tt))
for h in s['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for staff in s['staffs']:
    for p in staff['points']:p['source_lines']=[[x+dx,y+dy]for x,y in p['source_lines']]
for beam in b['beams']:
    beam['x_start']+=dx;beam['x_end']+=dx;beam['intercept']+=dy-beam['slope']*dx
    for a in beam['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for a in g['attacks']:
    a['x']+=dx;a['source_rail_y']+=dy
    for h in a['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for e in g['extra_events']:
    t=e['token']
    if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
for sp in g['octave_spans']:
    sp['x_start']+=dx;sp['x_end']+=dx;sp['intercept']+=dy-sp['slope']*dx
    for box in sp['dash_boxes']+[sp['digit_box']]+([sp['hook_box']]if sp.get('hook_box')else[]):box[0]+=dx;box[1]+=dy
shifted=plan(OUT/'source.png',c/'source.musicxml',OUT/'tokens.json',s,b,g)
def summarize(r):
    return [{'measure':p['measure'],'groups':[[h['step']+str(h['alter'])+str(h['octave'])for h in group['heads']]for group in p['groups']],
      'ordinary':[(e['head']['step'],e['head']['alter'],e['head']['octave'],e['onset'],e['duration'])for e in p['companion']],
      'principals':[(q['kind'],q['duration'],q['onset'],q.get('head',{}).get('octave'))for q in p['principals']]}for p in r['proposals']]
result={'original':summarize(original),'translated':summarize(shifted),'all_pass':bool(original['proposals'])and summarize(original)==summarize(shifted),'reference_used':False,'code_frozen':all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)}
(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['original','translated']}))
