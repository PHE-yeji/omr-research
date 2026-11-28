"""Evaluation-side localization of the frozen new-work errors."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from accidental_shapes import candidates
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
C=ROOT/'round14/op45-independent-test/baseline/page-04';CACHE=ROOT/'round14/op45-independent-test/page-04';OUT=ROOT/'round15';OUT.mkdir(exist_ok=True)
g=json.loads((CACHE/'source-events.json').read_text());gray=cv2.imread(str(C/'source.png'),0);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());unit=b['unit']
reference=json.loads((ROOT/'reference/op45-cadenza256-manual-author-source.json').read_text());expected=collections.defaultdict(list)
for e in reference['events']:expected[e['measure_index'],e['staff'],e['onset']].append(e['pitch'])
rows=[]
for mi in[7,8]:
    for staff in['1','2']:
        attacks=sorted([a for a in g['attacks']if a['measure']==mi and a['staff']==staff],key=lambda a:a['x'])
        for ordinal,a in enumerate(attacks):
            from fractions import Fraction
            onset=str(Fraction(ordinal,2));wanted=sorted(expected[mi,staff,onset]);observed=sorted(h['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[h['alter']]+str(h['octave'])for h in a['heads'])
            if wanted==observed:continue
            hh=[]
            for h in a['heads']:
                visible=h.get('visible_glyph_classifier',{});left=visible.get('previous_head_left_boundary');shapes=candidates(gray,h['center'],unit,left)
                hh.append({'head':h,'left_boundary':left,'shape_candidates':shapes})
            row={'measure':mi,'staff':staff,'onset':onset,'expected':wanted,'observed':observed,'attack':a,'head_probes':hh};rows.append(row)
            x=a['x'];ys=[h['center'][1]for h in a['heads']];box=[max(0,round(x-4.8*unit)),max(0,round(min(ys)-3*unit)),min(gray.shape[1],round(x+2*unit)),min(gray.shape[0],round(max(ys)+3*unit))]
            crop=gray[box[1]:box[3],box[0]:box[2]];name=f'm{mi:02}-staff{staff}-attack{ordinal:02}.png';cv2.imwrite(str(OUT/name),cv2.resize(crop,None,fx=2,fy=2));row['source_crop']=str(OUT/name)
            print(mi,staff,onset,wanted,'vs',observed,[(h['head']['head_id'],h['head'].get('visible_glyph_classifier',{}).get('kind'),[(v['classification']['kind'],round(v['classification']['distance'],2),round(v['classification']['margin'],2))for v in h['shape_candidates']])for h in hh])
(OUT/'op45-error-probes.json').write_text(json.dumps(rows,indent=2));(OUT/'op45-spans.json').write_text(json.dumps(g['octave_spans'],indent=2))
print('spans',[(x['staff_index'],x['x_start'],x['x_end'],x['confirmed'],x.get('continuation_to_staff'))for x in g['octave_spans']])
