"""Source-pixel counterfactuals for short beams and octave continuation."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build
from beam_graph import detect
from beam_groups import consolidate

def main():
    out=ROOT/'round8/evidence-controls';out.mkdir(exist_ok=True)
    c=ROOT/'round7/nocturne-independent-test/baseline/page-03'
    seg=json.loads((ROOT/'round7/nocturne-independent-test/page-03/augmented-segmentation.json').read_text())
    tokens=json.loads((c/'tokens.json').read_text());base=ROOT/'round8/checks-run1/nocturne'
    original=json.loads((base/'source-events.json').read_text());beams=json.loads((base/'beam-graph.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
    paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
    frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths];(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
    def selected(g):return [(h['head_id'],h['step'],h['alter'],h['octave'])for a in sorted(g['attacks'],key=lambda a:(a['measure'],a['staff_index'],a['x']))if a['staff']=='1'for h in a['heads']]
    rows=[]
    for condition in ['translate_all_evidence','erase_terminal_octave_hook','erase_source_prefix_C_flat','erase_one_short_beam_group']:
        p=out/condition;p.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(seg);tt=copy.deepcopy(tokens);bb=copy.deepcopy(beams)
        if condition=='translate_all_evidence':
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
        elif condition=='erase_terminal_octave_hook':
            terminal=next(s for s in original['octave_spans']if s.get('short_hook_actual_pixel_evidence'))
            x,y,w,h=terminal['hook_box'];im[max(0,y-2):y+h+3,max(0,x-3):x+w+3]=255
        elif condition=='erase_source_prefix_C_flat':
            # Actual flat glyph belonging to the lower C of the initial RH
            # octave chord, not the decoder pitch or an expected final note.
            source=next(e for e in original['source_prefix_accidental_evidence']if e['step']=='C'and e['written_octave']==5 and e['visible_glyph_classifier']['kind']=='flat')
            x,y=source['center'];im[round(y-1.7*beams['unit']):round(y+1.4*beams['unit']),round(x-2.1*beams['unit']):round(x-.6*beams['unit'])]=255
        else:
            a=next(a for a in original['attacks']if a.get('identity_context_from_adjacent_source_heads'))
            b=next(b for b in bb['beams']if b['id']==a['beam_id'])
            for x in range(round(b['x_start'])-2,round(b['x_end'])+3):
                for attack in b['attacks']:
                    for stroke in attack['stroke_evidence']['strokes']:
                        # Beam is near horizontal here; preserve the stems and
                        # heads below, removing only both thick source rails.
                        y=round(stroke['y']);h=round(stroke['thickness']/2)+2
                        if 0<=x<im.shape[1]:im[max(0,y-h):y+h+1,x]=255
        image=p/'source.png';cv2.imwrite(str(image),im);tp=p/'tokens.json';tp.write_text(json.dumps(tt))
        if condition=='erase_one_short_beam_group':bb=consolidate(image,detect(image,ss))
        g=build(image,c/'source.musicxml',tp,ss,bb,ROOT/'accidental-cnn/experiment3/model.pt');(p/'source-events.json').write_text(json.dumps(g,indent=2))
        if condition=='translate_all_evidence':passed=selected(g)==selected(original);expect='64 pitches and head identities unchanged'
        elif condition=='erase_terminal_octave_hook':passed=not any(s['confirmed']for s in g['octave_spans']);expect='unclosed lines never apply octave lift'
        elif condition=='erase_source_prefix_C_flat':passed=selected(g)!=selected(original);expect='later carried C-flat depends on actual prefix glyph'
        else:passed=len(selected(g))<64;expect='deleted source beam group not restored from melody repetition or count'
        row={'condition':condition,'passed':passed,'expected':expect,'selected_RH_heads':len(selected(g)),'targets':g['targets'],'automatic_publication_approved':False};rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
        assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)

if __name__=='__main__':main()
