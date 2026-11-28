"""Static evidence figure on actual frozen pixels; no score reference."""
import json
from pathlib import Path
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
R=Path(__file__).resolve().parents[1];O=R/'round68';stage=O/'op48-guarded-page-05-v1/page-05/page-05';load=lambda p:json.loads(Path(p).read_text());seg=load(stage/'augmented-segmentation.json');raw=load(stage/'raw-beam-graph.json');rail=next(b for b in raw['beams']if b.get('source')=='positive_cluster_terminal_stem_endpoints'and 390<b['x_start']<405 and 465<b['x_end']<480);gray=cv2.imread(str(R/'round67/unseen-op48no1/first-inference/baseline/page-05/source.png'),0);lx,ty,rx,by=355,2200,490,2510;crop=gray[ty:by,lx:rx];fig,axes=plt.subplots(1,2,figsize=(6.8,8.6));colors=['#a82832','#136d78','#7351a8']
for ax,title in zip(axes,['Original source pixels','Positive source ownership']):ax.imshow(crop,cmap='gray',vmin=0,vmax=255,extent=[lx,rx,by,ty]);ax.set_title(title,fontsize=12,pad=14);ax.axis('off')
for i,a in enumerate(rail['attacks']):
 color=colors[i];sx=a['stem_x'];ys=[]
 for h in a['heads']:
  head=seg['heads'][h['head_id']];cx,cy=head['center'];w,hh=head['size'];axes[1].add_patch(Ellipse((cx,cy),max(w,25)+6,max(hh,20)+6,fill=False,edgecolor=color,linewidth=1.7));ys.append(cy)
 beam_y=rail['slope']*sx+rail['intercept'];axes[1].plot([sx,sx],[beam_y,max(ys)],color=color,linewidth=1,alpha=.7);axes[1].text(sx,beam_y-12,str(i+1),ha='center',fontsize=11,color=color)
fig.suptitle('Recovered physical beam: 3 columns, 8 independently supported heads',fontsize=12,y=.97);fig.text(.5,.025,'This figure proves local ink ownership, not full-score rhythm correctness.',ha='center',fontsize=10,color='#444444');fig.subplots_adjust(top=.89,bottom=.07,wspace=.27);fig.savefig(O/'op48-source-owned-beam-v1.png',dpi=150);plt.close(fig);print('Saved source-only ownership figure')
