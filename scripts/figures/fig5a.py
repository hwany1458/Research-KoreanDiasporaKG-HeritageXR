import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
plt.rcParams['font.family']='Noto Sans CJK KR'
GREEN='#1fb07c'; RED='#e5484d'; GREY='#c9c8c3'; INK='#1a1a1a'; INK2='#444'
W,H=1340,462; dpi=100
fig=plt.figure(figsize=(W/dpi,H/dpi),dpi=dpi); fig.patch.set_facecolor('white')
X=lambda px:px/W; Y=lambda py:1-py/H
fig.text(X(33),Y(30),'(a)  Status of the 974 assertions and what the conservative projection releases',fontsize=13.5,fontweight='bold',color=INK,va='center')
ax=fig.add_axes([X(265),Y(335),X(885)-X(265),Y(100)-Y(335)])
kinds=['Name forms (439)','Identities (439)','Other statements (96)']
sup=[439,226,95]; dis=[0,12,0]; unr=[0,201,1]
y=[2,1,0]
ax.barh(y,sup,color=GREEN,height=0.55,label='supported'); ax.barh(y,dis,left=sup,color=RED,height=0.55,label='disputed')
ax.barh(y,unr,left=[a+b for a,b in zip(sup,dis)],color=GREY,height=0.55,label='unreviewed')
for yy,s,d,u in zip(y,sup,dis,unr):
    ax.text(s/2,yy,str(s),ha='center',va='center',color='white',fontsize=11,fontweight='bold')
    if d: ax.text(s+d/2,yy+0.42,str(d),ha='center',va='center',color=RED,fontsize=11,fontweight='bold')
    if u>20: ax.text(s+d+u/2,yy,str(u),ha='center',va='center',color=INK,fontsize=11)
    elif u: ax.text(s+d+u+6,yy,str(u),ha='left',va='center',color=INK,fontsize=11)
ax.set_yticks(y); ax.set_yticklabels(kinds,fontsize=12,color=INK2)
ax.set_xlim(0,460); ax.set_ylim(-0.4,2.4); ax.tick_params(axis='x',labelsize=10.5,colors=INK2)
ax.set_xlabel('assertions',fontsize=11.5,color=INK)
for s in ('top','right'): ax.spines[s].set_visible(False)
ax.legend(loc='lower center',bbox_to_anchor=(0.5,1.0),ncol=3,frameon=False,fontsize=11.5,handlelength=1.4,handleheight=0.8)
bx=fig.add_axes([0,0,1,1],facecolor='none'); bx.set_xlim(0,W); bx.set_ylim(H,0); bx.axis('off')
bx.add_patch(FancyBboxPatch((952,96),298,245,boxstyle='round,pad=0,rounding_size=12',facecolor='#e9f6ef',edgecolor='#444',lw=1.6))
bx.text(1101,129,'Materialized view',ha='center',va='center',fontsize=13,fontweight='bold',color=INK)
bx.text(1101,207,'217 triples\nsupported statements only;\nrelations to a person only\nwhere the identity is\nsupported',ha='center',va='center',fontsize=11,color=INK2,linespacing=1.35)
bx.annotate('',xy=(950,218),xytext=(905,218),arrowprops=dict(arrowstyle='-|>',color='#444',lw=1.6,mutation_scale=14))
bx.text(265,412,'rejected, withdrawn, superseded: 0 in this study.  The 12 disputed identities had completed reviews that did not settle the question;',fontsize=10.5,color=INK2,va='center')
bx.text(265,433,'none involved sources asserting different identities (Section 7.2).',fontsize=10.5,color=INK2,va='center')
fig.savefig('a.png',dpi=dpi,facecolor='white')
src=Image.open(_os.path.join(ROOT,'figures','source','image5.png')).convert('RGB')
a=Image.open('a.png').convert('RGB').resize((W,H)); out=src.copy(); out.paste(a,(0,0)); out.save('Fig5_v095.png'); print(src.size)
