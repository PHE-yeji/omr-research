"""Propose visible accidental glyphs from actual head-centered scan windows.

Unknown is an explicit result. Confidence is only a model score, not proof of
correctness. The caller must retain source and model identities for review.
"""
import hashlib
from pathlib import Path
import cv2,numpy as np,torch
from experiment import Classifier,CLASSES,crop_head
ALTERS={'flat':-1,'natural':0,'sharp':1,'double_sharp':2,'double_flat':-2}
class GlyphReader:
    def __init__(self,path,minimum_confidence=.8):
        torch.set_num_threads(4);self.path=Path(path);self.sha256=hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.minimum=minimum_confidence;checkpoint=torch.load(self.path,map_location='cpu',weights_only=False)
        if checkpoint['classes']!=CLASSES:raise ValueError('Incompatible visible glyph vocabulary')
        self.model=Classifier();self.model.load_state_dict(checkpoint['model']);self.model.eval()
    def read(self,gray,heads,unit,left_boundaries=None):
        if not heads:return {}
        crops=np.stack([crop_head(gray,h['center'],unit)for h in heads]);rows=[]
        # A dense run's previous note may carry its own accidental into this
        # broad window. Keep the original scale/context but hide pixels left
        # of the preceding physical head. Chord members share one boundary.
        for hi,left in (left_boundaries or {}).items():
            hx=heads[hi]['center'][0];xa=round(hx-3*unit);xb=round(hx+.8*unit)
            stop=round((left-xa)*crops.shape[2]/(xb-xa))
            crops[hi,:,:max(0,min(crops.shape[2],stop))]=255
        with torch.inference_mode():
            for i in range(0,len(crops),256):
                x=torch.from_numpy(crops[i:i+256,None]).float().div(255).neg().add(1)
                rows.extend(self.model(x).softmax(1).numpy())
        results={}
        for hi,(head,p,crop)in enumerate(zip(heads,rows,crops)):
            index=int(np.argmax(p));confidence=float(p[index]);label=CLASSES[index]
            results[hi]={'proposed_kind':label,'kind':label if confidence>=self.minimum else'unknown',
                         'confidence':confidence,'minimum_confidence':self.minimum,
                         'alter':ALTERS.get(label)if confidence>=self.minimum else None,
                         'source_center':head['center'],'source_crop_sha256':hashlib.sha256(crop.tobytes()).hexdigest(),
                         'crop_units':[-3,.8,-2.8,2.8],'model_sha256':self.sha256,
                         'previous_head_left_boundary':(left_boundaries or {}).get(hi),
                         'model_source':str(self.path),'basis':'actual_scan_window_visible_glyph_classifier',
                         'probabilities':{name:float(value)for name,value in zip(CLASSES,p)}}
        return results
