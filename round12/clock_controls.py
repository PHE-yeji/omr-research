"""Remove real ink while retaining all cached model/geometry answers."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_clock import plan,apply
c=ROOT/'round11/moonlight-independent-test/baseline/page-01';cache=ROOT/'round11/moonlight-independent-test/page-01';out=ROOT/'round12/evidence-controls';out.mkdir(exist_ok=True)
s0=json.loads((cache/'augmented-segmentation.json').read_text());b0=json.loads((cache/'beam-graph.json').read_text());t0=json.loads((c/'tokens.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
original=json.loads((ROOT/'round12/moonlight-final/plan.json').read_text());assert len(original['proposals'])==1;p0=original['proposals'][0];unit=b0['unit']
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(out/'frozen.json').write_text(json.dumps(frozen,indent=2));rows=[]
conditions=['erase_incoming_beam','erase_preceding_beam','erase_established_preceding_beam','erase_incoming_head','erase_simultaneous_partner_head','erase_sustained_blocker_heads','translate_complete_evidence']
for condition in conditions:
    folder=out/condition;folder.mkdir(exist_ok=True);im=gray.copy();ss=copy.deepcopy(s0);bb=copy.deepcopy(b0);tt=copy.deepcopy(t0)
    if condition.startswith('erase_')and condition.endswith('_beam'):
        key={'erase_incoming_beam':'incoming_source_beam','erase_preceding_beam':'preceding_source_beam','erase_established_preceding_beam':'established_preceding_beam'}[condition]
        beam=next(b for b in bb['beams']if b['id']==p0[key]['beam_id'])
        for x in range(round(beam['x_start'])-2,round(beam['x_end'])+3):
            y=round(beam['slope']*x+beam['intercept']);h=round(beam['thickness']/2)+2;im[max(0,y-h):y+h+1,x]=255
    elif condition=='erase_incoming_head':
        x,y=p0['incoming_source_beam']['head_centers'][0];im[round(y-.6*unit):round(y+.6*unit),round(x-.8*unit):round(x+.8*unit)]=255
    elif condition=='erase_simultaneous_partner_head':
        x,y=p0['simultaneous_source_chord_partners'][0]['center'];im[round(y-.6*unit):round(y+.6*unit),round(x-.8*unit):round(x+.8*unit)]=255
    elif condition=='erase_sustained_blocker_heads':
        for block in p0['independent_sustained_voice_blockers']:
            x,y=block['center'];im[round(y-.6*unit):round(y+.6*unit),round(x-.8*unit):round(x+.8*unit)]=255
    else:
        dx,dy=37,23;im=cv2.copyMakeBorder(im,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
        for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
        for staff in ss['staffs']:
            for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
        for beam in bb['beams']:
            beam['x_start']+=dx;beam['x_end']+=dx;beam['intercept']+=dy-beam['slope']*dx
            for a in beam['attacks']:
                a['stem_x']+=dx
                for h in a['heads']:h['stem_x']+=dx;h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['beam_y']+=dy
        for voice in tt:
            for t in voice:
                if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
    image=folder/'source.png';cv2.imwrite(str(image),im);tp=folder/'tokens.json';tp.write_text(json.dumps(tt))
    p=plan(image,c/'source.musicxml',tp,ss,bb);(folder/'plan.json').write_text(json.dumps(p,indent=2))
    if condition=='translate_complete_evidence':
        a=apply(p,ROOT/'round11/moonlight-independent-test/page-01/source.candidate.musicxml',folder/'candidate.musicxml')
        passed=len(p['proposals'])==1 and a['timing_or_voice_changes']==json.loads((ROOT/'round12/moonlight-final/candidate.source-clock-audit.json').read_text())['timing_or_voice_changes']
        expected='same four source-time corrections and cross-staff logical voice after joint37/23 translation'
    else:passed=not p['proposals'];expected='no scheduler override after actual supporting ink erased; cached model and beam answers retained'
    row={'condition':condition,'passed':passed,'proposal_count':len(p['proposals']),'expected':expected,'reference_used':False};rows.append(row)
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
