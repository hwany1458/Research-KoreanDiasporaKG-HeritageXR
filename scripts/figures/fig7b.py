import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from PIL import Image
plt.rcParams['font.family']='Noto Sans CJK KR'
TEAL='#0b7a78'; INK='#1f2d3d'; MUT='#4a5563'
W,H=1339,397; dpi=100
fig=plt.figure(figsize=(W/dpi,H/dpi),dpi=dpi); fig.patch.set_facecolor('white')
fig.text(47/W,1-28/H,'(b)  Consequences across 24 verified disagreement groups',fontsize=15.5,fontweight='bold',color=INK,va='center',family='DejaVu Sans')
ax=fig.add_axes([408/W,1-(925-620)/H,(1285-408)/W,(925-690)/H])
lost=[57,0,0]; hidden=[17,0,0]; false=[0,10,0]
ys=[2,1,0]; h=0.2
for y,l,hd,f in zip(ys,lost,hidden,false):
    for k,(v,kw) in enumerate([(l,dict(color=TEAL)),(hd,dict(facecolor='white',edgecolor=MUT,hatch='////',linewidth=0.8)),(f,dict(facecolor='#dfe3e8',edgecolor=MUT,linewidth=0.8))]):
        yy=y+0.24-k*0.24
        if v: ax.barh(yy,v,height=h,**kw); ax.text(v+0.6,yy,str(v),va='center',fontsize=10.5,fontweight='bold',color=INK)
        else: ax.text(0.6,yy,'0',va='center',fontsize=10,color=INK)
ax.set_yticks(ys); ax.set_yticklabels(['R1  Single value','R2  Repeated values,\nno qualifiers','R3  Qualified\nassertions'],fontsize=10.5,color=MUT)
ax.set_xlim(0,66); ax.set_xticks(range(0,61,10)); ax.tick_params(axis='x',labelsize=9,colors=MUT); ax.tick_params(axis='y',length=0,pad=14)
ax.set_xlabel('Count',fontsize=10.5,color=MUT); ax.set_ylim(-0.45,2.5)
for s in ('top','right','left'): ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#9aa3ad'); ax.grid(axis='x',color='#eceef1',lw=0.8); ax.set_axisbelow(True)
ax.legend(handles=[Patch(color=TEAL,label='Values lost (of 81 distinct values)'),Patch(facecolor='white',edgecolor=MUT,hatch='////',label='Real disagreements hidden (of 17)'),Patch(facecolor='#dfe3e8',edgecolor=MUT,label='False conflicts created')],
          loc='lower right',frameon=False,fontsize=9.5,labelcolor=MUT)
fig.savefig('b.png',dpi=dpi,facecolor='white')
src=Image.open(_os.path.join(ROOT,'figures','source','image7.png')).convert('RGB')
b=Image.open('b.png').convert('RGB').resize((W,H))
out=src.copy(); out.paste(Image.new('RGB',(W,1017-618),'white'),(0,618)); out.paste(b,(0,620)); out.save('Fig7_rq2_v094.png'); print(out.size)
