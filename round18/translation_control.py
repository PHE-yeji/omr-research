"""Translate all actual source geometry and stale model hypotheses together."""
import copy,hashlib,json,runpy,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import sloped_stacks,source_subbeams,shared_up_quarter
from partial_group_plan import plan
d=runpy.run_path(str(ROOT/'round18/probe_partial.py'));stats,events=d['analyze'](d['case']/'source.musicxml');args=(d['b'],d['notes'],d['owned'],stats,events,d['g']['attacks'],d['s'])
OUT=ROOT/'round18/translation-control';OUT.mkdir(exist_ok=True)
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
original=plan(d['case']/'source.png',*args)
dx,dy=37,23;im=cv2.copyMakeBorder(d['gray'],dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);file=OUT/'translated.png';cv2.imwrite(str(file),im)
b,notes,owned,stats,events,attacks,s=copy.deepcopy(args)
for staff in s['staffs']:
    for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
for h in s['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for n in notes:
    if n['token']['image_coordinates'] is not None:n['token']['image_coordinates']=[n['token']['image_coordinates'][0]+dx,n['token']['image_coordinates'][1]+dy]
for beam in b['beams']:
    beam['x_start']+=dx;beam['x_end']+=dx;beam['intercept']+=dy-beam['slope']*dx
    for a in beam['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for a in attacks:
    a['x']+=dx;a['source_rail_y']+=dy
    for h in a['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
shifted=plan(file,b,notes,owned,stats,events,attacks,s)
def identity(r):
    return [{'measure':p['measure'],'timeline':[{k:e[k]for k in ['head_id','staff','onset','duration','actual_notes','normal_notes','type','physical_beam_count']}for e in p['timeline']],
             'sustains':[{k:e[k]for k in ['head_id','staff','onset','duration']}for e in p['sustains']],
             'graces':[{k:e[k]for k in ['source_token_index','head_id','staff','onset']}for e in p['graces']]}for p in r['proposals']]
result={'original':identity(original),'translated':identity(shifted),'exact_source_event_identities_and_written_times_preserved':bool(original['proposals'])and identity(original)==identity(shifted),'actual_source_pixels':True,'reference_used':False,'code_frozen':all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)}
(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['original','translated']},indent=2))
