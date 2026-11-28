import argparse,copy,json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round44/source-controls-{a.shard}';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_counterstem_clock import plan
from source_counterstem_export import apply
from source_temporal_notes import read as temporal
import xml.etree.ElementTree as ET
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round43/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';candidate=ROOT/'round43/voice-final/entrypoint-cached-page03/source-volta-close/page-03.musicxml';seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];base=load(ROOT/'round44/counterstem-plan-v3.json');p=next(p for p in base['proposals']if p['measure']==11);g=cv2.imread(str(case/'source.png'),0);rows={r['head_id']:r for r in p['source_rows']};variants={}
def erase_head(hid):
 q=g.copy();x,y=rows[hid]['head']['center'];q[round(y-.7*u):round(y+.7*u),round(x-.8*u):round(x+.8*u)]=255;return q
for hid in [106,72,117]:variants[f'erase_source_head_{hid}']=erase_head(hid)
q=g.copy();x,y,w,h=p['source_clef_events'][0]['proof']['box'];q[y-2:y+h+2,x-2:x+w+2]=255;variants['erase_actual_small_midbar_clef']=q
q=g.copy();x,y,w,h=rows[102]['value']['value_proof']['dots'][0];q[y-1:y+h+1,x-1:x+w+1]=255;variants['erase_actual_slow_dot']=q
hh=p['source_hooks'][0]['proof'];q=g.copy()
for xx in range(hh['source_x_start'],hh['source_x_end']+2):
 yy=hh['slope']*xx+hh['intercept'];q[round(yy-.35*u):round(yy+.35*u)+1,xx]=255
variants['erase_actual_secondary_hook']=q
slow=next(r for r in p['source_rails']if r['stack']['count']==1);line=slow['stack']['actual_rails'][0];q=g.copy();xx=round((line['x_start']+line['x_end'])/2);yy=line['slope']*xx+line['intercept'];q[round(yy-.4*u):round(yy+.4*u),xx-4:xx+4]=255;variants['break_complete_slow_primary_rail']=q
line=p['source_rails'][0]['stack']['actual_rails'][0];q=g.copy();xx=round((line['x_start']+line['x_end'])/2);yy=line['slope']*xx+line['intercept'];q[round(yy-.6*u):round(yy+1.3*u),xx-4:xx+4]=255;variants['break_fast_actual_two_level_rail']=q
for j in [0,2]:
 q=g.copy();x,y,w,h=p['source_keys'][0]['source_glyphs'][j]['box'];q[y-1:y+h+1,x-1:x+w+1]=255;variants[f'erase_physical_key_glyph_{j}']=q
for hid,code,kind in [(116,0xe262,'sharp'),(117,0xe262,'sharp'),(72,0xe262,'sharp'),(116,0xe261,'natural')]:
 im=Image.fromarray(g);x,y=rows[hid]['head']['center'];ImageDraw.Draw(im).text((round(x-u),round(y)),chr(code),font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u)),fill=0,anchor='rs');variants[f'add_actual_{kind}_{hid}']=np.asarray(im)
records=[]
for j,(name,image)in enumerate(variants.items()):
 if j%2!=a.shard:continue
 path=OUT/(name+'.png');cv2.imwrite(str(path),image);r=plan(path,case/'source.musicxml',case/'tokens.json',seg,u,candidate);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));proposal=next((q for q in r['proposals']if q['measure']==11),None)
 if not name.startswith('add_actual_'):passed=proposal is None
 elif proposal is None:passed=True
 else:
  hid=int(name.rsplit('_',1)[1]);kind=name.split('_')[2];target=next(q for q in proposal['source_rows']if q['head_id']==hid);expected=0 if kind=='natural'else 1;passed=target['new_pitch'][1]==expected and target['explicit_source_accidental']is not None
  if hid in [116,117]and kind=='sharp':passed=passed and all(q['new_pitch'][1]==1 for q in proposal['source_rows']if q['actual_pitch']==['A',3]and q['staff']=='1'and q['x']>=target['x'])
  if passed:
   out=OUT/(name+'.musicxml');audit=apply(r,candidate,out);passed=bool(audit['changes']);(OUT/(name+'-export.json')).write_text(json.dumps(audit,indent=2))
   notes=[n for n in temporal(ET.parse(out).getroot())if n['measure']==11 and n['staff']==target['staff']and n['onset']==target['onset']and n['step']==target['new_pitch'][0]and n['octave']==target['new_pitch'][2]];passed=passed and len(notes)==1 and notes[0]['node'].findtext('accidental')==kind
 record={'name':name,'passed':passed,'proposed_measure11':proposal is not None,'proposals':[q['measure']for q in r['proposals']]};records.append(record);(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(record),flush=True);assert passed,name
(OUT/'results.json').write_text(json.dumps({'passed':len(records),'total':len(records),'all_passed':True,'records':records},indent=2))
