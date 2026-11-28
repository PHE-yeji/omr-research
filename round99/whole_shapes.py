"""Same whole-body tests, with every integer font size in the old range."""
import functools
import sys
import types
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round86'))
import source_whole_seconds as owning

@functools.lru_cache(maxsize=32)
def bank(unit):
    result=[]
    for name in ['Bravura.otf','Leland.otf']:
        for size in range(round(3.6*unit),round(4.8*unit)+1):
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),size)
            for code,kind in [(0xe0a2,'whole'),(0xe0a3,'half'),(0xe0a4,'filled')]:
                image=Image.new('L',(120,120),255)
                ImageDraw.Draw(image).text((30,60),chr(code),font=font,fill=0,anchor='ls')
                ink=(np.asarray(image)<140).astype('float32')
                yy,xx=np.where(ink)
                result.append(dict(kind=kind,font=name,scale=size/(4*unit),
                    font_size=size,ink=ink[yy.min():yy.max()+1,xx.min():xx.max()+1]))
    return result

def whole_body(gray,symbol,staff):
    checked=types.FunctionType(owning.whole_body.__code__,
        {**owning.whole_body.__globals__,'_bank':bank},owning.whole_body.__name__,owning.whole_body.__defaults__)
    result=checked(gray,symbol,staff)
    if result is not None:
        result['font_sampling']='all_integer_sizes_between_original_0.9_and1.2_scales_for_all_rivals'
        result['whole_shape_gates_unchanged']=True
    return result
