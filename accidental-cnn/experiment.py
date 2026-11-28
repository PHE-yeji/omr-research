"""Small generic-font accidental classifier experiment; no source answers used.

Synthetic validation is a training diagnostic, never a real OMR accuracy claim.
The labels identify visible glyphs, not their resulting musical pitch state.
"""
import argparse,hashlib,json,math,random,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
import torch
from torch import nn
ROOT=Path(__file__).resolve().parent
CLASSES=['none','flat','natural','sharp','double_sharp','double_flat']
CODES=[None,0xe260,0xe261,0xe262,0xe263,0xe264]
WIDTH,HEIGHT=64,96

class Classifier(nn.Module):
    def __init__(self):
        super().__init__();self.features=nn.Sequential(
            nn.Conv2d(1,16,3,padding=1),nn.BatchNorm2d(16),nn.SiLU(),nn.MaxPool2d(2),
            nn.Conv2d(16,32,3,padding=1),nn.BatchNorm2d(32),nn.SiLU(),nn.MaxPool2d(2),
            nn.Conv2d(32,64,3,padding=1),nn.BatchNorm2d(64),nn.SiLU(),nn.MaxPool2d(2),
            nn.Conv2d(64,96,3,padding=1),nn.BatchNorm2d(96),nn.SiLU(),nn.AdaptiveAvgPool2d((6,4)))
        self.head=nn.Sequential(nn.Flatten(),nn.Linear(96*6*4,128),nn.SiLU(),nn.Dropout(.15),nn.Linear(128,len(CLASSES)))
    def forward(self,x):return self.head(self.features(x))

def crop_head(gray,center,unit):
    x,y=center;xa=round(x-3*unit);xb=round(x+.8*unit);ya=round(y-2.8*unit);yb=round(y+2.8*unit)
    canvas=np.full((yb-ya,xb-xa),255,np.uint8)
    lx=max(0,xa);rx=min(gray.shape[1],xb);ty=max(0,ya);by=min(gray.shape[0],yb)
    if rx>lx and by>ty:canvas[ty-ya:by-ya,lx-xa:rx-xa]=gray[ty:by,lx:rx]
    return cv2.resize(canvas,(WIDTH,HEIGHT),interpolation=cv2.INTER_AREA)

def generate(count,seed):
    rng=random.Random(seed);np_rng=np.random.default_rng(seed)
    font_paths=[ROOT/'fonts/Bravura.otf',ROOT/'fonts/Leland.otf']
    fonts={(str(p),size):ImageFont.truetype(str(p),size)for p in font_paths for size in range(40,105)}
    digits={size:ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',size)for size in range(13,30)}
    images=np.empty((count,HEIGHT,WIDTH),np.uint8);labels=np.empty(count,np.int64)
    unit=20.;ww,hh=120,156;cx,cy=86,78
    for i in range(count):
        label=i%len(CLASSES);labels[i]=label
        canvas=Image.new('L',(ww,hh),255);draw=ImageDraw.Draw(canvas)
        font=fonts[(str(rng.choice(font_paths)),rng.randrange(42,100))]
        line_unit=unit*rng.choice([.5,.65,.8,1.,1.])
        # Staff and ledger contexts vary independently of the target symbol.
        offset=rng.randrange(-10,11)*unit/2
        if rng.random()<.95:
            for j in range(-2,3):
                y=cy+offset+j*line_unit
                if 0<y<hh:draw.line((0,y,ww,y+rng.uniform(-1,1)),fill=rng.randrange(0,100),width=rng.choice([1,1,2]))
        head_y=cy+rng.uniform(-1.5,1.5);head_w=font.getbbox(chr(0xe0a4),anchor='ls')[2]
        draw.text((cx-head_w/2,head_y),chr(0xe0a4),font=font,anchor='ls',fill=rng.randrange(0,80))
        if rng.random()<.95:
            direction=rng.choice([-1,1]);sx=cx+direction*head_w*.38
            draw.line((sx,head_y,sx+rng.uniform(-1,1),head_y-direction*rng.uniform(40,65)),fill=rng.randrange(0,150),width=rng.choice([1,2]))
        if rng.random()<.8:
            for j in rng.sample(range(-6,7),rng.randrange(1,6)):
                y=cy+j*line_unit
                draw.line((cx-1.05*unit,y,cx+1.05*unit,y),fill=0,width=rng.choice([1,2]))
        if label:
            code=chr(CODES[label]);gw=font.getbbox(code,anchor='ls')[2]
            distance=rng.uniform(.85,1.7)*unit
            origin=cx-distance-gw/2
            draw.text((origin,cy+rng.uniform(-3.5,3.5)),code,font=font,anchor='ls',fill=rng.randrange(0,80))
        # Chords require classifying the target head, not an accidental on a
        # nearby chord tone at the same x. Training only isolated notes gives
        # misleadingly perfect synthetic scores and fails on real cadenzas.
        if rng.random()<.65:
            ny=cy+rng.choice([-5,-4,-3,-2,2,3,4,5])*line_unit/2
            nx=cx+rng.choice([0,0,0,-.4,.4])*unit
            draw.text((nx-head_w/2,ny),chr(0xe0a4),font=font,anchor='ls',fill=rng.randrange(0,90))
            if abs(ny-cy)>1.2*unit and rng.random()<.45:
                code=chr(rng.choice(CODES[1:]));gw=font.getbbox(code,anchor='ls')[2]
                draw.text((nx-rng.uniform(1.0,2.0)*unit-gw/2,ny),code,font=font,anchor='ls',fill=0)
        # Fingering and neighboring heads are negative/context features.
        if rng.random()<.55:
            df=digits[rng.randrange(13,28)]
            draw.text((cx+rng.uniform(-1.7,.3)*unit,cy-rng.uniform(1.4,3.0)*unit),str(rng.randrange(1,6)),font=df,fill=rng.randrange(0,90),anchor='mm')
        if rng.random()<.6:
            nx=cx-rng.uniform(2.0,3.3)*unit;ny=cy+rng.randrange(-4,5)*unit/2
            draw.text((nx-head_w/2,ny),chr(0xe0a4),font=font,anchor='ls',fill=rng.randrange(0,100))
            draw.line((nx-head_w*.4,ny,nx-head_w*.4,ny+40),fill=0,width=1)
            if rng.random()<.6:
                code=chr(rng.choice(CODES[1:]));gw=font.getbbox(code,anchor='ls')[2]
                draw.text((nx-rng.uniform(.8,1.5)*unit-gw/2,ny),code,font=font,anchor='ls',fill=0)
        if rng.random()<.4:
            y=cy+rng.choice([-1,1])*rng.uniform(1.5,3.4)*unit
            draw.line((0,y,ww,y+rng.uniform(-5,5)),fill=0,width=rng.randrange(3,9))
        if rng.random()<.5:
            by=cy-rng.uniform(1.8,4.0)*unit
            draw.arc((-ww*.6,by,ww*1.5,by+rng.uniform(1.0,4.0)*unit),190,350,fill=0,width=rng.choice([1,2]))
        if rng.random()<.08:
            draw.text((cx-rng.uniform(1.8,3.3)*unit,cy),chr(rng.choice([0xe050,0xe4e5,0xe4e4])),font=font,anchor='ls',fill=0)
        gray=np.array(canvas)
        matrix=cv2.getRotationMatrix2D((cx,cy),rng.uniform(-2.5,2.5),1)
        matrix[0,0]*=rng.uniform(.92,1.08);matrix[0,1]+=rng.uniform(-.05,.05)
        gray=cv2.warpAffine(gray,matrix,(ww,hh),borderValue=255)
        if rng.random()<.45:gray=cv2.GaussianBlur(gray,(3,3),rng.uniform(.2,.8))
        if rng.random()<.25:
            gray=cv2.erode(gray,np.ones((rng.choice([1,2]),rng.choice([1,2])),np.uint8))
        gray=np.clip(gray.astype(np.float32)*rng.uniform(.72,1.05)+rng.uniform(-15,30)+np_rng.normal(0,rng.uniform(0,8),gray.shape),0,255).astype(np.uint8)
        images[i]=crop_head(gray,(cx,cy),unit)
    return images,labels

def train(args):
    torch.set_num_threads(4);torch.manual_seed(args.seed);np.random.seed(args.seed)
    device='cuda'if torch.cuda.is_available()else'cpu'
    start=time.perf_counter();images,labels=generate(args.samples+args.validation,args.seed)
    args.out.mkdir(exist_ok=True,parents=True)
    # Independent randomization seeds prevent exact augmentation reuse.
    val_images,val_labels=generate(args.validation,args.seed+1000)
    train_x=torch.from_numpy(images[:args.samples,None]).float().div(255).neg().add(1)
    train_y=torch.from_numpy(labels[:args.samples]);val_x=torch.from_numpy(val_images[:,None]).float().div(255).neg().add(1);val_y=torch.from_numpy(val_labels)
    grid=Image.new('L',(WIDTH*12,HEIGHT*3),255)
    for i in range(36):grid.paste(Image.fromarray(images[i]),((i%12)*WIDTH,(i//12)*HEIGHT))
    grid.save(args.out/'synthetic-training-contact.png')
    model=Classifier().to(device);optimizer=torch.optim.AdamW(model.parameters(),lr=.0015,weight_decay=.0001)
    loader=torch.utils.data.DataLoader(torch.utils.data.TensorDataset(train_x,train_y),batch_size=256,shuffle=True,num_workers=0)
    rows=[]
    for epoch in range(args.epochs):
        model.train();loss_sum=0.;correct=0;seen=0
        for x,y in loader:
            x=x.to(device);y=y.to(device);optimizer.zero_grad(set_to_none=True);logits=model(x);loss=nn.functional.cross_entropy(logits,y,label_smoothing=.02);loss.backward();optimizer.step()
            loss_sum+=loss.item()*len(y);correct+=(logits.argmax(1)==y).sum().item();seen+=len(y)
        model.eval();vc=0
        with torch.inference_mode():
            for i in range(0,len(val_y),256):vc+=(model(val_x[i:i+256].to(device)).argmax(1).cpu()==val_y[i:i+256]).sum().item()
        row={'epoch':epoch+1,'train_accuracy':correct/seen,'synthetic_validation_accuracy':vc/len(val_y),'loss':loss_sum/seen,'seconds':round(time.perf_counter()-start,2)}
        rows.append(row);print(json.dumps(row),flush=True)
        torch.save({'model':model.state_dict(),'classes':CLASSES,'seed':args.seed,'synthetic_training_samples':args.samples,
                    'source_real_images_used_for_training':False,'crop':{'left_units':3,'right_units':.8,'vertical_units':2.8,'width':WIDTH,'height':HEIGHT}},args.out/'model.pt')
        (args.out/'training.json').write_text(json.dumps({'device':device,'rows':rows,'real_score_accuracy_established':False,
                                                       'font_sources':json.loads((ROOT/'fonts/sources.json').read_text())},indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--samples',type=int,default=18000);ap.add_argument('--validation',type=int,default=1800);ap.add_argument('--epochs',type=int,default=7);ap.add_argument('--seed',type=int,default=20261111);ap.add_argument('--out',type=Path,default=ROOT/'experiment1');args=ap.parse_args();train(args)
