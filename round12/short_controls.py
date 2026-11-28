import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from short_octave_source import plan
c=ROOT/'round11/op53-full-entrypoint/baseline/page-05';cache=ROOT/'round11/op53-full-entrypoint/page-05';out=ROOT/'round12/short-controls';out.mkdir(exist_ok=True)
seg=json.loads((cache/'augmented-segmentation.json').read_text());tokens=json.loads((c/'tokens.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
original=json.loads((ROOT/'round12/short-regression/op53-page-05/plan.json').read_text());assert len(original['changes'])==2
span=original['spans'][original['changes'][0]['span_index']];u=span['unit'];rows=[]
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
for condition in ['erase_actual8','erase_actual_dashes','erase_terminal_hook','erase_one_chord_head','erase_independent_ledger_anchors','translate_complete_evidence']:
    folder=out/condition;folder.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(seg);tt=copy.deepcopy(tokens)
    if condition=='erase_actual8':
        x,y,w,h=span['digit_box'];im[y-1:y+h+1,x-1:x+w+1]=255
    elif condition=='erase_actual_dashes':
        for x,y,w,h in span['dash_boxes']:im[y-1:y+h+1,x-1:x+w+1]=255
    elif condition=='erase_terminal_hook':
        x,y,w,h=span['hook_box'];im[y-2:y+h+2,x-3:x+w+3]=255
    elif condition=='erase_one_chord_head':
        x,y=original['changes'][0]['head_center'];im[round(y-.6*u):round(y+.6*u),round(x-.8*u):round(x+.8*u)]=255
    elif condition=='erase_independent_ledger_anchors':
        upper=next(c for c in original['changes']if c['pitch_geometry_evidence']['method']=='measured_ledger_strokes');x,y=upper['head_center']
        for stroke in upper['pitch_geometry_evidence']['ledger_strokes']:
            ly=round(stroke['y']);h=round(stroke['thickness']/2)+2;im[ly-h:ly+h+1,round(x-1.2*u):round(x+1.2*u)]=255
    else:
        dx,dy=37,23;im=cv2.copyMakeBorder(im,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
        for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
        for staff in ss['staffs']:
            for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
        for voice in tt:
            for t in voice:
                if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
    image=folder/'source.png';cv2.imwrite(str(image),im);tp=folder/'tokens.json';tp.write_text(json.dumps(tt))
    p=plan(image,c/'source.musicxml',tp,ss);(folder/'plan.json').write_text(json.dumps(p,indent=2))
    changes=lambda a:[(c['measure_note_index'],c['step'],c['original_octave'],c['new_octave'])for c in a['changes']]
    passed=changes(p)==changes(original)if condition=='translate_complete_evidence'else not p['changes']
    rows.append({'condition':condition,'passed':passed,'octave_changes':len(p['changes']),'cached_model_notes_retained':True,'reference_used':False})
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[-1]),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
