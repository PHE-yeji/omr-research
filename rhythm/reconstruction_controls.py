"""Ablate real source evidence and rerun the complete cadenza reconstruction."""
import argparse,copy,hashlib,json,shutil,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from split_touching_heads import augment
from beam_graph import detect
from source_cadenza import build,export_candidate
case=ROOT.parent/'reuse-validation/runs/liebestraum3-p02'
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'round4/reconstruction-controls-final');args=ap.parse_args()
out=args.out;out.mkdir(exist_ok=True,parents=True)
source=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());tokens=json.loads((case/'tokens.json').read_text())
baseline=json.loads((ROOT/'rhythm/liszt-p2-source-events.json').read_text())
beams=json.loads((ROOT/'rhythm/liszt-p2-augmented-beams.json').read_text())
frozen_paths=list(sorted((ROOT/'scripts').glob('*.py')))+[ROOT/'rhythm'/name for name in ['source_cadenza.py','flat_symbols.py','beam_graph.py','split_touching_heads.py']]
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in frozen_paths]
(out/'inference-frozen.json').write_text(json.dumps(frozen,indent=2))
def musical(graph):
    return [(a['measure'],a['staff'],sorted((h['step'],h['alter'],h['octave'])for h in a['heads']))
            for a in sorted(graph['attacks'],key=lambda a:(a['measure'],a['staff'],a['staff_index'],a['x']))]
rows=[]
for condition in ['remove_flat_glyphs','remove_octave_digits','remove_upper_long_beam','remove_source_quarter_rest','translate_all_evidence']:
    folder=out/condition;folder.mkdir(exist_ok=True);gray=source.copy();ss=copy.deepcopy(seg);tt=copy.deepcopy(tokens)
    masks=folder/'masks';masks.mkdir(exist_ok=True);original_masks=ROOT/'rhythm/liszt-p2-masks'
    shutil.copy2(original_masks/'notehead.png',masks/'notehead.png');mapping=json.loads((original_masks/'mapping.json').read_text())
    if condition=='remove_flat_glyphs':
        boxes={tuple(h['accidental_glyph']['box'])for a in baseline['attacks']for h in a['heads']if 'accidental_glyph'in h}
        for x,y,w,h in boxes:gray[max(0,y-2):y+h+2,max(0,x-2):x+w+2]=255
    elif condition=='remove_octave_digits':
        for span in baseline['octave_spans']:
            x,y,w,h=span['digit_box'];gray[y-2:y+h+2,x-2:x+w+2]=255
    elif condition=='remove_upper_long_beam':
        top=max((b for b in beams['beams']if b['heads']>=30),key=lambda b:b['heads'])
        for x in range(top['x_start']-5,top['x_end']+5):
            y=round(top['slope']*x+top['intercept']);gray[y-12:y+13,x]=255
    elif condition=='remove_source_quarter_rest':
        decision=next(d for d in baseline['rest_decisions']if d['measure']==min(baseline['targets']) and d['staff']=='1')
        x,y,w,h=decision['source_evidence']['box'];gray[y-3:y+h+3,x-3:x+w+3]=255
    else:
        dx,dy=37,23;gray=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
        for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
        for staff in ss['staffs']:
            for p in staff['points']:p['source_lines']=[[x+dx,y+dy]for x,y in p['source_lines']]
        for voice in tt:
            for t in voice:
                if t['image_coordinates']is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
        mapping['origin']=[mapping['origin'][0]+dx,mapping['origin'][1]+dy]
    (masks/'mapping.json').write_text(json.dumps(mapping,indent=2))
    image=folder/'source.png';cv2.imwrite(str(image),gray)
    primary=folder/'source.musicxml';shutil.copy2(case/'source.musicxml',primary)
    token_path=folder/'tokens.json';token_path.write_text(json.dumps(tt))
    augmented=augment(image,ss,masks);physical=detect(image,augmented);graph=build(image,primary,token_path,augmented,physical)
    (folder/'source-events.json').write_text(json.dumps(graph,indent=2))
    candidate=folder/'candidate.musicxml';audit=export_candidate(graph,candidate)
    if condition=='translate_all_evidence':
        passed=musical(graph)==musical(baseline);expectation='same_pitches_chords_and_source_order_after_translation'
    elif condition=='remove_flat_glyphs':
        passed=musical(graph)!=musical(baseline) and bool(graph['review']);expectation='flat_state_depends_on_actual_source_glyphs_not_model_answers'
    elif condition=='remove_octave_digits':
        passed=not any(h['octave_shift']for a in graph['attacks']for h in a['heads']);expectation='no_octave_shift_after_removing_real_digits'
    elif condition=='remove_upper_long_beam':
        passed=min(baseline['targets'])not in graph['targets'];expectation='missing_source_beam_prevents_reconstructing_that_measure'
    else:
        passed=any(not m['voice_end_placeholders_equal']for m in audit['measures']) and bool(graph['review']);expectation='missing_real_rest_exposes_unaligned_placeholder_voices_for_review'
    row={'condition':condition,'passed':passed,'expectation':expectation,'targets':graph['targets'],
         'source_heads':sum(len(a['heads'])for a in graph['attacks']),'review_items':len(graph['review']),
         'automatic_publication_approved':False,'voice_endpoints_equal':[m['voice_end_placeholders_equal']for m in audit['measures']]}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
    assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256']for e in frozen)
