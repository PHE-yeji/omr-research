import copy,json,shutil,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round62'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_document_volta import plan
from source_document_ties import sha
O=R/'round62/complete-source-controls-v1';O.mkdir(exist_ok=False);base=json.loads((R/'round62/satie-plan-v1.json').read_text());candidate=Path(base['candidate']);chain=base['proposals'][0]['source_chain'];rows=[]
for name,piece_index,action in [('cut_start_line',0,'line'),('cut_continuation_line',1,'line'),('erase_continuation_number',1,'label'),('erase_terminal_bar',1,'bar')]:
 folder=O/name;folder.mkdir();pp=copy.deepcopy(base['pages']);manifest=json.loads((Path(pp[0]['case']).parent/'manifest.json').read_text());manifest['pages']=[];piece=chain[piece_index]
 for row in pp:
  original=Path(row['case']);case=folder/f'page-{row["page"]:02}';case.mkdir()
  for file in ['source.png','source.musicxml','tokens.json','segmentation.json']:shutil.copy2(original/file,case/file)
  if row['page']==piece['page']:
   g=cv2.imread(str(case/'source.png'),0)
   if action=='line':x,y,w,h=piece['piece']['box'];cv2.rectangle(g,(x+w//2-5,y-3),(x+w//2+5,y+h+3),255,-1)
   elif action=='label':x,y,w,h=piece['piece']['label_box'];cv2.rectangle(g,(x-2,y-2),(x+w+2,y+h+2),255,-1)
   else:x,y,w,h=piece['span']['end_boundary']['members'][-1]['source_box'];cv2.rectangle(g,(x-2,y),(x+w+2,y+h),255,-1)
   cv2.imwrite(str(case/'source.png'),g)
  row['case']=str(case.resolve());manifest['pages'].append({'page':row['page'],'directory':str(case.resolve()),'source_image_sha256':sha(case/'source.png')})
 (folder/'manifest.json').write_text(json.dumps(manifest,indent=2));p=plan(pp,candidate);(folder/'plan.json').write_text(json.dumps(p,indent=2));rows.append({'name':name,'passed':not p['proposals'],'reviews':[q['reason']for q in p['review']]});(O/'progress.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True);assert not p['proposals'],name
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'records':rows},indent=2))
