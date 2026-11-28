"""Read-only source coverage for first Satie failures; no proposal changes."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'rhythm'),str(R/'scripts')]
from octave_lines import staff_lines
from score_mapping import align
O=R/'round62';manifest=json.loads((R/'round61/new-work-satie/first-inference/manifest.json').read_text());failure=json.loads((R/'round61/new-work-satie/first-whole-work-evaluation.json').read_text());bad={q['measure_index']:q for q in failure['rows']if not q['strict_complete']};rows=[];offset=0
for page in manifest['pages']:
 case=Path(page['case']);g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());tt=json.loads((case/'tokens.json').read_text());base,reject=align(ET.parse(case/'source.musicxml').getroot(),tt);inventory=json.loads((O/'ordinary-inventory'/f'page{page["page"]}.json').read_text());mapping=page['xml_boundary_measure_map']
 for global_measure,f in bad.items():
  local=global_measure-offset;nn=[n for n in base if mapping.get(str(n['measure']),mapping.get(n['measure']))==local];points=[n['token'].get('image_coordinates')for n in nn];points=[p for p in points if p]
  if not points:continue
  xx,yy=np.mean(points,axis=0);si=min(range(0,len(seg['staffs'])-1,2),key=lambda j:abs(np.mean([staff_lines(seg['staffs'][j],xx)[2],staff_lines(seg['staffs'][j+1],xx)[2]])-yy));candidates=[q for q in inventory['candidates']if q['staff_indices']==[si,si+1]and q['barlines'][0]['x']<xx<q['barlines'][1]['x']]
  if len(candidates)!=1:continue
  c=candidates[0];u=np.mean(np.diff(staff_lines(seg['staffs'][si],xx)));a,b=map(round,[c['barlines'][0]['x'],c['barlines'][1]['x']]);top=round(staff_lines(seg['staffs'][si],xx)[0]-5*u);bottom=round(staff_lines(seg['staffs'][si+1],xx)[-1]+3*u);path=O/f'remaining-source-measure{global_measure}.png';cv2.imwrite(str(path),g[max(0,top):min(g.shape[0],bottom),a:b+1]);source_heads=[{'id':q['id'],'pitch':[q['step'],q['octave']],'type':q['value']['type'],'head':q['head'],'value':q['value']}for q in c['rows']]
  rows.append({'measure':global_measure,'page':page['page'],'staff_indices':[si,si+1],'source_crop':str(path),'source_inventory_issues':c['issues'],'source_heads':source_heads,'source_actual_reduced_graces':c.get('source_reduced_graces',[]),'baseline_tokens':[{'pitch':[n['step'],n['alter'],n['octave']],'onset':n['onset'],'duration':n['duration'],'grace':n['grace'],'voice':n['voice'],'point':n['token'].get('image_coordinates')}for n in nn],'fixed_first_failure':f})
 offset+=len(ET.parse(page['candidate']).findall('part/measure'))
(O/'remaining-note-source-diagnosis.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'measure':q['measure'],'issues':q['source_inventory_issues'],'crop':q['source_crop']}for q in rows],indent=2))
