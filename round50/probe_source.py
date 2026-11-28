"""Source-only value/head inventory for candidate measures; no reference read."""
import argparse,json,sys,cv2,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round50';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_temporal_notes import read
from source_assignment import assign
from repair_octave import written_index
from source_quantized_clock import value
from source_mixed_lobes import fit
from source_paired_clock import physical_bars
from source_small_clef_context import build,at
from ledger_pitch import read as ledger
from octave_lines import staff_lines
ap=argparse.ArgumentParser();ap.add_argument('--measure',type=int,required=True);args=ap.parse_args();case=ROOT/'round48/actual-page1-development/baseline/page-01';folder=ROOT/'round48/entrypoint-page1-development/page-01';seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);root=ET.parse(case/'source.musicxml').getroot();tt=json.loads((case/'tokens.json').read_text());nn,reject=align(root,tt);temporal=read(root)
for n,t in zip(nn,temporal):n['clef']=t['clef']
owned,context=assign(nn,seg,[],g,2,{1:0},written_index);clefs=build(g,seg,tt);selected=[(i,n)for i,n in enumerate(nn)if n['measure']==args.measure];sis=sorted({owned[i]['staff_index']for i,n in selected if i in owned});mid=float(np.mean([n['token']['image_coordinates'][0]for i,n in selected]));bars=physical_bars(g,seg['staffs'][sis[0]],seg['staffs'][sis[-1]],mid,u);minx=min(n['token']['image_coordinates'][0]for i,n in selected);maxx=max(n['token']['image_coordinates'][0]for i,n in selected);left=max(b['x']for b in bars if b['x']<minx-.4*u);right=min(b['x']for b in bars if b['x']>maxx+.4*u);rows=[]
for hid,h in enumerate(seg['heads']):
    x,y=h['center']
    if not left+.2*u<x<right-.2*u:continue
    si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));ys=staff_lines(seg['staffs'][si],x)
    if not ys[0]-5*u<y<ys[-1]+5*u:continue
    clef=at(clefs,si,x);v=value(g,h,seg['staffs'][si],u);geo=None if clef is None else ledger(h,seg['staffs'][si],clef[0],g);owners=[{'ordinal':i,'model':{k:n[k]for k in ['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']},'token':n['token'],'assignment':owned[i]}for i,n in selected if i in owned and owned[i]['head_id']==hid];rows.append({'head_id':hid,'head':h,'staff_index':si,'source_value':v,'source_pitch':None if geo is None else['CDEFGAB'[geo['index']%7],geo['index']//7],'geometry':geo,'owners':owners,'shape_fits':fit(g,h,seg['staffs'][si],u)})
result={'measure':args.measure,'source':str(case/'source.png'),'source_primary':str(case/'source.musicxml'),'source_tokens':str(case/'tokens.json'),'segmentation':str(folder/'augmented-segmentation.json'),'unit':u,'staff_indices':sis,'barlines':[left,right],'physical_head_inventory':rows,'unowned_model_notes':[{'ordinal':i,'model':{k:n[k]for k in ['staff','voice','onset','duration','step','alter','octave','grace','chord']},'token':n['token']}for i,n in selected if i not in owned],'reference_used':False};(OUT/f'measure{args.measure}-inventory.json').write_text(json.dumps(result,indent=2));print(json.dumps({'measure':args.measure,'sis':sis,'barlines':[left,right],'heads':[{'hid':r['head_id'],'xy':r['head']['center'],'pitch':r['source_pitch'],'size':r['head']['size'],'value':None if r['source_value']is None else {k:r['source_value'].get(k)for k in ['type','dots','up','beam_level']},'model':[(q['ordinal'],q['model'])for q in r['owners']]}for r in rows],'unowned_model':result['unowned_model_notes']},indent=2))
ya=max(0,round(staff_lines(seg['staffs'][sis[0]],mid)[0]-5*u));yb=min(g.shape[0],round(staff_lines(seg['staffs'][sis[-1]],mid)[-1]+5*u));cv2.imwrite(str(OUT/f'measure{args.measure}-source.png'),g[ya:yb,round(left):round(right)])
