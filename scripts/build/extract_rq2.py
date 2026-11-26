import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import json,re
from rdflib import Graph,Namespace,RDF,URIRef
from rdflib.namespace import RDFS
K=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/'); D='https://hwany1458.github.io/korean-diaspora-kg/kdc/data/'; OA=Namespace('http://www.w3.org/ns/oa#')
PROV=Namespace('http://www.w3.org/ns/prov#')
g=Graph().parse(_os.path.join(ROOT,'graph','2026-10-01','v2_assertions.ttl'))
rows=[]
for a in g.subjects(RDF.type,K.Assertion):
    m=re.search(r'assertion/rq2/K(\d+)_(\d+)$',str(a))
    if not m: continue
    k,n=int(m.group(1)),int(m.group(2))
    o=g.value(a,RDF.object); val=str(g.value(a,K.valueAsWritten) or o)
    ev=g.value(a,K.evidence); sel=g.value(ev,OA.hasSelector)
    revs={str(rv).split('/review/')[-1]:(str(g.value(rv,K.outcome)).split('/')[-1],str(g.value(rv,K.rationale))) for rv in g.objects(a,K.review)}
    rows.append(dict(k=k,n=n,item=str(g.value(a,PROV.wasDerivedFrom)).split('/')[-1],subj=str(g.value(a,RDF.subject)).replace(D,''),
      pred=str(g.value(a,RDF.predicate)),obj=str(o),obj_is_uri=isinstance(o,URIRef),prop=str(g.value(a,K.attributeLabel)),val=val,
      role=str(g.value(a,K.sourceRoleLabel)) if g.value(a,K.sourceRoleLabel) else None,quote=str(g.value(sel,OA.exact)) if sel else None,
      status=str(g.value(a,K.status)).split('/')[-1],revs=revs))
rows.sort(key=lambda r:r['n'])
dis={}
for d in g.subjects(RDF.type,K.Disagreement):
    k=int(str(d).split('/')[-1]); dis[k]=dict(verdict=str(g.value(d,K.verdict)),type=str(g.value(d,K.disagreementType)).split('/')[-1],comment=str(g.value(d,RDFS.comment)),cross=str(g.value(d,K.crossCheck)))
json.dump(dict(rows=rows,dis=dis),open(_os.path.join(ROOT,'data','rq2_oct1.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
import collections
print(len(rows),len(dis),collections.Counter(r['status'] for r in rows))
for r in rows:
    if r['k'] in (11,44,45,31): print(r['k'],r['n'],r['item'],r['prop'],'|',r['val'][:60],'|',list(r['revs']))
