"""Real-source ablations for accidental proposals and source-event rebuild."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'accidental-cnn'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from glyph_reader import GlyphReader
from source_cadenza import build,export_candidate
out=ROOT/'round5/glyph-controls';out.mkdir(exist_ok=True)
model=ROOT/'accidental-cnn/experiment3/model.pt';reader=GlyphReader(model)
case=ROOT.parent/'reuse-validation/runs/liebestraum3-p05';source=cv2.imread(str(case/'source.png'),0)
folder=ROOT/'round5/runner-p5/liebestraum3-p05';seg=json.loads((folder/'augmented-segmentation.json').read_text());beams=json.loads((folder/'beam-graph.json').read_text());baseline=json.loads((folder/'source-events.json').read_text())
unit=beams['unit'];all_heads=[h for a in baseline['attacks']for h in a['heads']]
selected=[]
for kind in ['natural','flat','sharp']:
    head=next(h for h in all_heads if h['visible_glyph_classifier']['kind']==kind)
    selected.append((kind,head))
results=[]
for kind,head in selected:
    gray=source.copy();x,y=head['center'];xa=round(x-1.9*unit);xb=round(x-.48*unit);ya=round(y-1.9*unit);yb=round(y+1.9*unit)
    gray[ya:yb,xa:xb]=255
    p=out/('removed-'+kind+'.png');cv2.imwrite(str(p),gray)
    original=reader.read(source,[{'center':head['center']}],unit)[0]
    removed=reader.read(gray,[{'center':head['center']}],unit)[0]
    passed=removed['kind']!=kind
    results.append({'condition':'erase_actual_'+kind,'head_id':head['head_id'],'source_box':[xa,ya,xb-xa,yb-ya],
                    'original':original['kind'],'after':removed['kind'],'after_proposed':removed['proposed_kind'],
                    'after_confidence':removed['confidence'],'passed':passed})
# Full reconstruction must be invariant to absolute image coordinates.
dx,dy=37,23;shifted=cv2.copyMakeBorder(source,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
ss=copy.deepcopy(seg);bb=copy.deepcopy(beams);tokens=json.loads((case/'tokens.json').read_text())
for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for staff in ss['staffs']:
    for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
for b in bb['beams']:
    b['x_start']+=dx;b['x_end']+=dx;b['intercept']+=dy-b['slope']*dx
    for a in b['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:
            h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for voice in tokens:
    for t in voice:
        if t['image_coordinates']is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
p=out/'translated.png';cv2.imwrite(str(p),shifted);t=out/'translated.tokens.json';t.write_text(json.dumps(tokens))
g=build(p,case/'source.musicxml',t,ss,bb,model);(out/'translated.source-events.json').write_text(json.dumps(g,indent=2))
def signature(graph):return [(a['measure'],a['staff'],sorted((h['step'],h['alter'],h['octave'])for h in a['heads']))for a in sorted(graph['attacks'],key=lambda a:(a['measure'],a['staff'],a['x']))]
results.append({'condition':'translate_image_beams_geometry_tokens','passed':signature(g)==signature(baseline),
                'original_heads':sum(len(a['heads'])for a in baseline['attacks']),'translated_heads':sum(len(a['heads'])for a in g['attacks'])})
# Delete all actual classified accidental regions, leave geometric notes and
# decoder answers unchanged. The candidate must not retain the same pitches.
gray=source.copy()
for h in all_heads:
    if h['visible_glyph_classifier']['kind']in ['none','unknown']:continue
    x,y=h['center'];gray[max(0,round(y-1.9*unit)):round(y+1.9*unit),max(0,round(x-1.9*unit)):round(x-.48*unit)]=255
p=out/'all-classified-accidentals-removed.png';cv2.imwrite(str(p),gray)
g=build(p,case/'source.musicxml',case/'tokens.json',seg,beams,model)
(out/'all-removed.source-events.json').write_text(json.dumps(g,indent=2))
audit=export_candidate(g,out/'all-removed.candidate.musicxml')
results.append({'condition':'erase_accidentals_keep_decoder_answers_and_head_geometry','passed':signature(g)!=signature(baseline),
                'review_items':len(g['review']),'automatic_publication_approved':False})
(out/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
