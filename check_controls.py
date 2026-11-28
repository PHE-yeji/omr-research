"""Actual-image evidence ablations and coordinate invariance, not accuracy scores."""
import argparse,copy,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'scripts'))
from repair_octave import repair
from atomic_octave import publish
ap=argparse.ArgumentParser();ap.add_argument('--round',type=Path,default=ROOT/'round3');ap.add_argument('--out',type=Path,default=ROOT/'controls-round3');ap.add_argument('--heldout-only',action='store_true');args=ap.parse_args()
out=args.out;out.mkdir(exist_ok=True,parents=True)
rows=[]
cases=[('nocturne-op9-2-p08',ROOT.parent/'reuse-validation/runs/nocturne-op9-2-p08'),
                  ('chopin-nocturnes-op27-p09',ROOT/'heldout/chopin-nocturnes-op27-p09'),
                  ('polonaise-op44-p03',ROOT.parent/'reuse-validation/runs/polonaise-op44-p03')]
if args.heldout_only:cases=[('liszt-p09',ROOT/'heldout-round3/liszt/page-09'),('liszt-p15',ROOT/'heldout-round3/liszt/page-15')]
for name,case in cases:
    original=cv2.imread(str(case/'source.png'),0)
    geometry=json.loads((case/'segmentation.json').read_text());tokens=json.loads((case/'tokens.json').read_text())
    primary=case/'source.musicxml'
    baseline_path=case/'candidate.octave-audit.json' if args.heldout_only else args.round/(name+'.candidate.octave-audit.json')
    baseline=json.loads(baseline_path.read_text())
    folder=out/name;folder.mkdir(exist_ok=True)
    for kind in ['remove_digits','remove_dots','remove_hooks','remove_heads','remove_coordinates','translated']:
        gray=original.copy();seg=copy.deepcopy(geometry);tt=copy.deepcopy(tokens)
        if kind in ['remove_digits','remove_dots','remove_hooks']:
            for span in baseline['spans']:
                boxes=[span['digit_box']] if kind=='remove_digits' else span['dash_boxes'] if kind=='remove_dots' else [span['hook_box']]
                for box in boxes:
                    if box is None:continue
                    x,y,w,h=box;gray[max(0,y-2):y+h+2,max(0,x-2):x+w+2]=255
        if kind=='remove_heads':seg['heads']=[]
        if kind=='remove_coordinates':
            for voice in tt:
                for t in voice:t['image_coordinates']=None
        if kind=='translated':
            dx,dy=37,23
            gray=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
            for h in seg['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
            for staff in seg['staffs']:
                for p in staff['points']:p['source_lines']=[[x+dx,y+dy] for x,y in p['source_lines']]
            for voice in tt:
                for t in voice:
                    if t['image_coordinates'] is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
        image=folder/(kind+'.png');cv2.imwrite(str(image),gray)
        tokenfile=folder/(kind+'.tokens.json');tokenfile.write_text(json.dumps(tt))
        candidate=folder/(kind+'.candidate.musicxml')
        audit=repair(image,primary,tokenfile,seg,candidate)
        publication=publish(primary,candidate,audit,folder/(kind+'.published.musicxml'))
        if kind=='translated':passed=audit['changes']==baseline['changes']
        else:passed=audit['modified_notes']==0
        row={'case':name,'condition':kind,'candidate_changes':audit['modified_notes'],
             'published_changes':publication['published_modified_notes'],'confirmed_spans':sum(s['confirmed'] for s in audit['spans']),
             'expectation': 'same_pitch_differences_as_original' if kind=='translated' else 'no_candidate_pitch_changes',
             'passed':passed}
        rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
