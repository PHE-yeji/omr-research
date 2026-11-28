"""Ablate actual scan evidence; preserve model answers to expose dependence."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build,export_candidate
from ledger_pitch import read
from run_checks import schema

def main():
    out=ROOT/'round7/evidence-controls';out.mkdir(exist_ok=True)
    paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'accidental-cnn/glyph_reader.py']
    frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths]
    (out/'frozen.json').write_text(json.dumps(frozen,indent=2))
    base=ROOT/'round7/checks-run1/rhapsody-p5';original=json.loads((base/'source-events.json').read_text())
    seg=json.loads((ROOT/'round5/rhapsody-test/page-05/augmented-segmentation.json').read_text())
    beams=json.loads((base/'beam-graph.json').read_text());tokens=json.loads((ROOT/'round5/rhapsody-test/baseline/page-05/tokens.json').read_text())
    gray=cv2.imread(original['source'],0);rows=[]
    def content(g):return [(a['measure'],a['logical_voice'],[(h['step'],h['alter'],h['octave'],h['staff'])for h in a['heads']])for a in sorted(g['attacks'],key=lambda a:(a['measure'],a['system_index'],a['x']))]
    for condition in ['translate_complete_source','erase_prefix_B_sharp','erase_actual_lower_treble_clef']:
        p=out/condition;p.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(seg);bb=copy.deepcopy(beams);tt=copy.deepcopy(tokens)
        if condition=='translate_complete_source':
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
        elif condition=='erase_prefix_B_sharp':
            # Actual glyph immediately to the left of the merged B4/D5 blob.
            im[786:833,776:805]=255
        else:
            im[1050:1147,1811:1871]=255
            # Token is part of the model answer. Retain it: current clef
            # inference does not visually validate the glyph, so this control
            # must expose the missing dependency instead of claim a pass.
        image=p/'source.png';cv2.imwrite(str(image),im);tp=p/'tokens.json';tp.write_text(json.dumps(tt))
        graph=build(image,Path(original['primary']),tp,ss,bb,ROOT/'accidental-cnn/experiment3/model.pt')
        (p/'source-events.json').write_text(json.dumps(graph,indent=2));candidate=p/'candidate.musicxml';export_candidate(graph,candidate);schema().assertValid(__import__('lxml').etree.parse(str(candidate)))
        if condition=='translate_complete_source':passed=content(graph)==content(original);meaning='identical_pitches_staff_sequence_and_voice_after_translation'
        elif condition=='erase_prefix_B_sharp':
            before=next(h for a in original['attacks']for h in a['heads']if h['head_id']==276)
            after=next(h for a in graph['attacks']for h in a['heads']if h['head_id']==276)
            passed=before['alter']==1 and after['alter']==0;meaning='B4_carry_changes_when_real_prefix_accidental_erased'
        else:passed=content(graph)!=content(original);meaning='must_change_or_flag_clef_after_real_clef_erased_current_gap'
        row={'condition':condition,'passed':passed,'expectation':meaning,'full_pitch_rhythm_accuracy_claimed':False};rows.append(row);print(json.dumps(row),flush=True)
    s=json.loads((ROOT/'round5/rhapsody-test/page-02/augmented-segmentation.json').read_text());im=cv2.imread(str(ROOT/'round5/rhapsody-test/baseline/page-02/source.png'),0);h=s['heads'][359]
    before=read(h,s['staffs'][0],('G',2,0),im);erased=im.copy()
    for c in before['evidence']['ledger_strokes']:
        y=round(c['y']);x=round(h['center'][0]);erased[y-4:y+5,x-16:x+17]=255
    after=read(h,s['staffs'][0],('G',2,0),erased)
    rows.append({'condition':'erase_actual_ledger_anchors','passed':before['index']==44 and after['index']==43,'before_index':before['index'],'after_index':after['index'],'cached_head_unchanged':True})
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[-1]),flush=True)
    assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)

if __name__=='__main__':main()
