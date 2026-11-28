"""Capture actual segmentation pixels and their source coordinate mapping."""
import argparse,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'homr'))
import torch
torch.set_num_threads(4)
import onnxruntime as ort
ort.preload_dlls()
import homr.main as main
ap=argparse.ArgumentParser();ap.add_argument('image',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
cfg=main.ProcessingConfig(False,False,False,False,-1,True,True,False,False)
single=main.detect_single_staffs(str(args.image),cfg);pred=single.predictions
origin=single.to_input_image((0,0));unit=single.to_input_image((1,1))
meta={'source':str(args.image),'source_sha256':hashlib.sha256(args.image.read_bytes()).hexdigest(),'origin':list(map(float,origin)),
      'scale':[float(unit[i]-origin[i]) for i in [0,1]],'predicted_shape':list(pred.notehead.shape)}
for name in ['notehead','symbols','stems_rest','staff','clefs_keys']:
    cv2.imwrite(str(args.out/(name+'.png')),getattr(pred,name).astype(np.uint8)*255)
(args.out/'mapping.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta))
