"""Counterfactual source controls retain cached decoder mistakes."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_accidentals import plan
case=ROOT/'round10/schubert-independent-test/baseline/page-01';out=ROOT/'round11/evidence-controls';out.mkdir(exist_ok=True)
seg=json.loads((case/'segmentation.json').read_text());tt=json.loads((case/'tokens.json').read_text());gray=cv2.imread(str(case/'source.png'),0)
original=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,ROOT/'accidental-cnn/experiment3/model.pt')
assert len(original['changes'])==2
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
rows=[]
for condition in ['erase_target_sharps_only','erase_cancellation_naturals_only','erase_previous_note_sharps','translate_all_evidence']:
    p=out/condition;p.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(seg);tokens=copy.deepcopy(tt)
    if condition=='translate_all_evidence':
        dx,dy=37,23;im=cv2.copyMakeBorder(im,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
        for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
        for staff in ss['staffs']:
            for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
        for voice in tokens:
            for t in voice:
                if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
    else:
        if condition=='erase_target_sharps_only':glyphs=[e['glyph']for e in original['changes']]
        elif condition=='erase_cancellation_naturals_only':glyphs=[e['cancellation_prefix_glyphs'][0]for e in original['changes']]
        else:glyphs=[e['glyph']for e in original['source_glyph_evidence']if e['measure']in[5,13]and e['onset']=='0']
        for g in glyphs:
            x,y,w,h=g['box'];im[y:y+h,x:x+w]=255
    image=p/'source.png';cv2.imwrite(str(image),im);tokens_path=p/'tokens.json';tokens_path.write_text(json.dumps(tokens))
    a=plan(image,case/'source.musicxml',tokens_path,ss,ROOT/'accidental-cnn/experiment3/model.pt')
    (p/'plan.json').write_text(json.dumps(a,indent=2))
    def changes(g):return [(x['xml_note_index'],x['new_alter'],x['reason'])for x in g['changes']]
    if condition=='erase_target_sharps_only':passed=not a['changes'];expect='no sharp correction without actual target sharp despite retained model mistake and preceding F-sharp'
    else:passed=changes(a)==changes(original);expect='same two corrections; neither cancellation natural nor previous accidental nor absolute coordinates supplies the target sharp'
    row={'condition':condition,'passed':passed,'expected':expect,'changed_notes':len(a['changes']),'reference_used':False};rows.append(row)
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
