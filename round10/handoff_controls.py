"""Erase independent printed evidence; retain model predictions."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build
from beam_graph import detect
from beam_groups import consolidate
out=ROOT/'round10/handoff-controls';out.mkdir(exist_ok=True)
c=ROOT/'round9/arabesque-independent-test/baseline/page-01';cache=ROOT/'round9/arabesque-independent-test/page-01'
seg=json.loads((cache/'augmented-segmentation.json').read_text());bb0=json.loads((cache/'beam-graph.json').read_text())
tokens=json.loads((c/'tokens.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
original=json.loads((ROOT/'round10/checks-final/arabesque/source-events.json').read_text())
proposal=next(iter(original['measured_tuplet_measures'].values()))
paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths];(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
def musical(g):return [(a['duration'],a.get('measured_tuplet'),[(h['head_id'],h['step'],h['alter'],h['octave'],h['staff'])for h in a['heads']])for a in sorted(g['attacks'],key=lambda a:a['x'])]
rows=[]
for condition in [f'erase_digit_{i}'for i in range(4)]+['erase_all_digits','erase_physical_beam_group','translate_all_evidence']:
    p=out/condition;p.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(seg);bb=copy.deepcopy(bb0);tt=copy.deepcopy(tokens)
    if condition.startswith('erase_digit_')or condition=='erase_all_digits':
        groups=proposal['groups']if condition=='erase_all_digits'else[proposal['groups'][int(condition[-1])]]
        for group in groups:
            x,y,w,h=group['digit_evidence']['box'];im[y-2:y+h+2,x-2:x+w+2]=255
    elif condition=='erase_physical_beam_group':
        b=next(b for b in bb['beams']if b['id']==proposal['groups'][1]['beam_id'])
        for x in range(round(b['x_start'])-2,round(b['x_end'])+3):
            for a in b['attacks']:
                for stroke in a['stroke_evidence']['strokes']:
                    y=round(stroke['y']+b['slope']*(x-a['stem_x']));h=round(stroke['thickness']/2)+2
                    im[max(0,y-h):y+h+1,x]=255
    else:
        dx,dy=37,23;im=cv2.copyMakeBorder(im,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
        for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
        for staff in ss['staffs']:
            for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
        for b in bb['beams']:
            b['x_start']+=dx;b['x_end']+=dx;b['intercept']+=dy-b['slope']*dx
            for a in b['attacks']:
                a['stem_x']+=dx
                for h in a['heads']:h['stem_x']+=dx;h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['beam_y']+=dy
        for voice in tt:
            for t in voice:
                if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
    image=p/'source.png';cv2.imwrite(str(image),im);tp=p/'tokens.json';tp.write_text(json.dumps(tt))
    if condition=='erase_physical_beam_group':bb=consolidate(image,detect(image,ss))
    g=build(image,c/'source.musicxml',tp,ss,bb,ROOT/'accidental-cnn/experiment3/model.pt',True)
    (p/'source-events.json').write_text(json.dumps(g,indent=2))
    passed=musical(g)==musical(original)if condition=='translate_all_evidence'else not g['measured_tuplet_measures']
    row={'condition':condition,'passed':passed,'measured_measures':list(g['measured_tuplet_measures']),'reference_used':False};rows.append(row)
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
