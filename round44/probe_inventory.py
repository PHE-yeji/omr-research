"""Independent actual head/clef/value inventory for remaining source44; no edits."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44';sys.path[:0]=[str(ROOT/'round44'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_clef_context import build,at
from source_quantized_clock import value
from source_hollow_centres import refine
from source_alternating_clock import physical_bars
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_glyph_ownership import read as glyphs
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';g=cv2.imread(str(case/'source.png'),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];ctx=load(ROOT/'round42/clef-context.json');replacement=load(ROOT/'round42/next-source44-smaller-clef-competition.json');oldclef=next(c for c in ctx['by_staff']['6']if c.get('token_index')==364);oldclef.update(replacement);(OUT/'diagnostic-context.json').write_text(json.dumps(ctx,indent=2));old=next(p for p in load(ROOT/'round40/next-source-inventory.json')if p['label']==44);aa=[r['assignment']for r in old['rows']if r['assignment']];sis=sorted({a['staff_index']for a in aa});xmin=min(a['head']['center'][0]for a in aa);xmax=max(a['head']['center'][0]for a in aa);bars=physical_bars(g,seg['staffs'][sis[0]],seg['staffs'][sis[1]],(xmin+xmax)/2,u);lb=max((b for b in bars if b['x']<xmin-.4*u),key=lambda b:b['x']);rb=min((b for b in bars if b['x']>xmax+.4*u),key=lambda b:b['x']);rows=[]
for hid,h in enumerate(seg['heads']):
    x,y=h['center']
    if not lb['x']+.3*u<x<rb['x']-.3*u:continue
    si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));ys=staff_lines(seg['staffs'][si],x)
    if not ys[0]-5*u<y<ys[-1]+5*u:continue
    cp=at(ctx,si,x)
    if cp is None:continue
    v=value(g,h,seg['staffs'][si],u);geo=ledger(h,seg['staffs'][si],cp[0],g)
    if v is None and not any(a['head_id']==hid for a in aa):continue
    row={'head_id':hid,'head':h,'staff':str(si%2+1),'staff_index':si,'clef':cp[0],'geometry':geo,'actual_pitch':None if geo is None else['CDEFGAB'[geo['index']%7],geo['index']//7],'value':v,'original_owners':[{'ordinal':r['ordinal'],'model':r['model']}for r in old['rows']if r['assignment']and r['assignment']['head_id']==hid]};rows.append(row)
gg=glyphs(g,[{'measure':11,'heads':[{'head_id':r['head_id'],'center':r['head']['center'],'staff':r['staff']}]}for r in rows],u,{r['head_id']:lb['x']+.3*u for r in rows})
for r in rows:r['isolated_actual_accidental']=gg.get(r['head_id'])
result={'source_rows':sorted(rows,key=lambda r:(r['head']['center'][0],r['staff'])),'source_barlines':[lb,rb],'candidate_not_modified':True,'existing_repaired_physical_staff_not_same_as_original_assignment':True};(OUT/'next-source44-physical-inventory.json').write_text(json.dumps(result,indent=2))
for r in result['source_rows']:print(json.dumps({'head':r['head_id'],'xy':r['head']['center'],'staff':r['staff'],'pitch':r['actual_pitch'],'residual':None if not r['geometry']else r['geometry']['residual'],'type':None if not r['value']else r['value']['type'],'dots':None if not r['value']else r['value']['dots'],'owners':[o['ordinal']for o in r['original_owners']],'glyph':None if not r['isolated_actual_accidental']else r['isolated_actual_accidental']['kind']}))
