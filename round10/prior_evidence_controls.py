"""Remove actual printed evidence while retaining model answers/cached heads."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build
from beam_graph import detect
from beam_groups import consolidate

def main():
    out=ROOT/'round10/prior-evidence-controls';out.mkdir(exist_ok=True)
    c=ROOT/'round8/op27-independent-test/baseline/page-06';cached=ROOT/'round8/op27-independent-test/page-06'
    original=json.loads((ROOT/'round9/checks-run1/op27/source-events.json').read_text())
    seg=json.loads((cached/'augmented-segmentation.json').read_text());beams=json.loads((cached/'beam-graph.json').read_text())
    tokens=json.loads((c/'tokens.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
    paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
    frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths];(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
    def musical(g):return [(a['measure'],a['duration'],a.get('measured_tuplet'),[(h['head_id'],h['step'],h['alter'],h['octave'])for h in a['heads']])for a in sorted(g['attacks'],key=lambda a:a['x'])]
    proposal=next(iter(original['measured_tuplet_measures'].values()));rows=[]
    for condition in ['erase_both_actual_digits','erase_one_actual_digit','erase_companion_normal_group_beams','translate_complete_evidence','erase_actual_octave_hook']:
        p=out/condition;p.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(seg);bb=copy.deepcopy(beams);tt=copy.deepcopy(tokens)
        if condition in['erase_both_actual_digits','erase_one_actual_digit']:
            for group in proposal['groups'][:1 if condition=='erase_one_actual_digit'else 2]:
                x,y,w,h=group['digit_evidence']['box'];im[y-2:y+h+2,x-2:x+w+2]=255
        elif condition=='erase_companion_normal_group_beams':
            b=next(b for b in bb['beams']if b['id']==proposal['companion_source_beam_ids'][0])
            for a in b['attacks']:
                for stroke in a['stroke_evidence']['strokes']:
                    y=round(stroke['y']);h=round(stroke['thickness']/2)+2
                    im[y-h:y+h+1,round(b['x_start']):round(b['x_end'])+1]=255
        elif condition=='erase_actual_octave_hook':
            span=next(s for s in original['octave_spans']if s['staff_index']==8)
            x,y,w,h=span['hook_box'];im[y-2:y+h+2,x-3:x+w+3]=255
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
        if condition=='erase_companion_normal_group_beams':bb=consolidate(image,detect(image,ss))
        g=build(image,c/'source.musicxml',tp,ss,bb,ROOT/'accidental-cnn/experiment3/model.pt',True)
        (p/'source-events.json').write_text(json.dumps(g,indent=2))
        if condition=='translate_complete_evidence':passed=musical(g)==musical(original);expected='same complete28 pitches, source IDs, measured ratio and durations'
        elif condition=='erase_actual_octave_hook':passed=musical(g)!=musical(original)and not any(s['confirmed']and s['staff_index']==8 for s in g['octave_spans']);expected='actual hook is required for second-group octave shift'
        else:passed=not g['measured_tuplet_measures'];expected='measured ratio is not inferred from attack count after printed or normal-count evidence erased'
        row={'condition':condition,'passed':passed,'expected':expected,'measured_measures':list(g['measured_tuplet_measures']),
             'reference_used_by_inference':False,'automatic_publication_approved':False};rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
        assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)

if __name__=='__main__':main()
