import sys, math, collections
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from rdflib import Graph
plt.rcParams['font.family']='Noto Sans CJK KR'
G=Graph().parse(sys.argv[1])
Q='''PREFIX kdc:<https://hwany1458.github.io/korean-diaspora-kg/kdc/> PREFIX rdf:<http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?name ?rec ?s ?ist WHERE { ?n a kdc:Assertion ; rdf:subject ?rec ; rdf:object ?name ; kdc:script ?s . ?i rdf:subject ?n ; rdf:predicate kdc:refersTo ; rdf:object <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/person/P001> ; kdc:status ?ist . }'''
forms=collections.defaultdict(lambda: dict(n=0,ok=True,sc=None))
for r in G.query(Q):
    f=forms[str(r.name)]; f['n']+=1; f['sc']=str(r.s); f['ok']&=str(r.ist).endswith('supported')
def grp(sc): return 'Latin' if sc=='라틴' else ('Hangul' if '한글' in sc else 'Hanja')
by=collections.defaultdict(list)
for k,v in forms.items(): by[grp(v['sc'])].append((k,v))
COL={'Latin':'#2b7bd9','Hangul':'#e8683a','Hanja':'#4b3aa6'}
SP={'Latin':(118,242),'Hangul':(-55,55),'Hanja':(255,285)}
fig=plt.figure(figsize=(7.2,5.2)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(-1.75,1.75); ax.set_ylim(-1.45,1.2); ax.axis('off'); ax.set_aspect('equal')
R0=0.22; R=0.75
for g,L in by.items():
    L.sort(key=lambda kv:(-kv[1]['n'],kv[0])); a0,a1=SP[g]
    for i,(name,v) in enumerate(L):
        t=math.radians(a0+(a1-a0)*i/max(1,len(L)-1)); r=R if g!='Hanja' else R*0.75
        x,y=r*math.cos(t),r*math.sin(t); xs,ys=R0*math.cos(t),R0*math.sin(t)
        ax.plot([xs,x],[ys,y],color=COL[g],alpha=0.75,lw=1.0+0.9*(v['n']-1),ls='-' if v['ok'] else (0,(3,2)),solid_capstyle='butt',zorder=1)
        ax.plot([x],[y],'o',color=COL[g],ms=5,zorder=3)
        lab=f"({v['n']})  {name}" if math.cos(t)<-0.05 else f"{name}  ({v['n']})"
        ha='right' if math.cos(t)<-0.05 else 'left'
        if g=='Hanja':
            if i==0: ha='right'; xx=x-0.03; yy=y-0.03; lab=f"({v['n']})  {name}"
            elif i==len(L)-1: ha='left'; xx=x+0.03; yy=y-0.03; lab=f"{name}  ({v['n']})"
            else: ha='center'; xx=x; yy=y-0.05; lab=f"{name}  ({v['n']})"
        else: xx=x+(-0.04 if ha=='right' else 0.04); yy=y+0.02
        ax.text(xx,yy,lab,ha=ha,va='center' if (g!='Hanja' or ha!='center') else 'top',fontsize=8.2,color='#222')
ax.add_patch(plt.Circle((0,0),R0,facecolor='#e8f5ee',edgecolor='#1aab7a',lw=1.6,zorder=4))
ax.text(0,0.035,'P001',ha='center',va='center',fontsize=11,fontweight='bold',zorder=5); ax.text(0,-0.06,'Ahn Chang Ho',ha='center',va='center',fontsize=7.4,color='#555',zorder=5)
n=lambda g:len(by[g])
for x,g in ((-1.7,'Latin'),(-0.4,'Hangul'),(0.75,'Hanja')):
    ax.plot([x],[1.12],'o',color=COL[g],ms=7); ax.text(x+0.06,1.12,f'{"Latin script" if g=="Latin" else g} ({n(g)} forms)',va='center',fontsize=8.8)
tot=sum(v['n'] for v in forms.values())
ax.text(-1.7,-1.22,f'Assertion graph (CQ1): {len(forms)} distinct forms in {tot} form–record pairs; line width = number of records.\nDashed line: identity not confirmed by the source (disputed or unreviewed).\nFlat Dublin Core: the best single string, "Dosan Chang Ho Ahn", retrieves 5 of the {tot} pairs.',fontsize=7.3,color='#555',va='top',linespacing=1.5)
fig.savefig(sys.argv[2],dpi=300,facecolor='white'); print(len(forms),tot,[k for k,v in forms.items() if not v['ok']])
