"""Regression fixtures for shapes_v3 (Supplementary S6.2, Table S11)."""
import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import copy, csv
from rdflib import Graph, Namespace, Literal, URIRef, RDF
from rdflib.namespace import PROV, XSD
from pyshacl import validate
KDC=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/'); D=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/data/'); OA=Namespace('http://www.w3.org/ns/oa#')
M=Graph().parse(_os.path.join(ROOT,'graph','v3_assertions.ttl')); M.parse(_os.path.join(ROOT,'graph','ext_run1.ttl')); SH=Graph().parse(_os.path.join(ROOT,'shapes','shapes_v3.ttl'))
print('model proposals', len(set(M.subjects(KDC.assertionOrigin, KDC.modelProposal))))
def closure(seeds):
    G=Graph(); seen=set(); todo=list(seeds)
    while todo:
        s=todo.pop()
        if s in seen: continue
        seen.add(s)
        for p,o in M.predicate_objects(s):
            G.add((s,p,o))
            if isinstance(o,URIRef) and str(o).startswith(str(D)) and p not in (RDF.type,) and '/person/' not in str(o) and p!=PROV.used:
                todo.append(o)
            if isinstance(o,URIRef):
                for t in M.objects(o,RDF.type): G.add((o,RDF.type,t))
    return G
sup=D['assertion/name/R0012']                       # verified name form, supported
dis=next(a for a in M.subjects(KDC.status,KDC.disputed))
mp=next(a for a in M.subjects(KDC.assertionOrigin,KDC.modelProposal) if (a,RDF.predicate,None) in M and M.value(a,RDF.predicate)!=KDC.refersTo)
run=M.value(mp,PROV.wasGeneratedBy); snap=M.value(M.value(mp,KDC.evidence),OA.hasSource)
base=closure([sup,dis,mp])
for s in (run,):
    for p,o in M.predicate_objects(s):
        if p==PROV.used and o!=snap: continue
        base.add((s,p,o))
for p,o in M.predicate_objects(snap): base.add((snap,p,o))
for o in base.objects(snap,KDC.snapshotOf): base.add((o,RDF.type,KDC.Record))
# a second supported assertion, for N07
sup2=D['assertion/name/R0014']; base+=closure([sup2])
for o in list(base.objects(run,PROV.used)):
    if o!=snap: base.remove((run,PROV.used,o)); base.remove((o,None,None))
def run_case(cid,desc,expect,g):
    c,rg,t=validate(g,shacl_graph=SH,inference='none',advanced=True)
    nodes=len(set(rg.objects(None,Namespace('http://www.w3.org/ns/shacl#').focusNode)))
    ok=(c==expect); print(f'{cid} | {desc} | {"Yes" if expect else "No"} | {"Yes" if c else "No"} | {nodes} | {"PASS" if ok else "FAIL"}')
    return [cid,desc,'Yes' if expect else 'No','Yes' if c else 'No',nodes,'PASS' if ok else 'FAIL']
rows=[]
def case(cid,desc,expect,f=None,seed=None):
    g=copy.deepcopy(base)
    if f: f(g)
    rows.append(run_case(cid,desc,expect,g))
ev=lambda g,a:g.value(a,KDC.evidence)
cur=lambda g,a:g.value(a,KDC.currentReview)
case('P01','Verified name form, supported',True)
case('P02','Identity left unresolved, disputed with an uncertain current review',True)
case('P03','Model proposal with its extraction run and snapshot',True)
case('N01','Subject replaced with a literal',False,lambda g:(g.remove((sup,RDF.subject,None)),g.add((sup,RDF.subject,Literal('x')))))
case('N02','Predicate replaced with a literal',False,lambda g:(g.remove((sup,RDF.predicate,None)),g.add((sup,RDF.predicate,Literal('x')))))
case('N03','Evidence link removed',False,lambda g:g.remove((sup,KDC.evidence,None)))
case('N04','Current-review link removed from a supported assertion',False,lambda g:g.remove((sup,KDC.currentReview,None)))
case('N05','Reviewer association removed',False,lambda g:g.remove((cur(g,sup),PROV.wasAssociatedWith,None)))
case('N06','Review time replaced with an untyped literal',False,lambda g:(g.remove((cur(g,sup),PROV.endedAtTime,None)),g.add((cur(g,sup),PROV.endedAtTime,Literal('2026-09-30')))))
case('N07',"Current review taken from another assertion's history",False,lambda g:(lambda r:(g.remove((sup,KDC.currentReview,None)),g.add((sup,KDC.currentReview,r))))(cur(g,sup2)))
case('N08','Reject outcome on the current review of a supported assertion',False,lambda g:(g.remove((cur(g,sup),KDC.outcome,None)),g.add((cur(g,sup),KDC.outcome,KDC.reject))))
case('N09','Evidence source replaced with a literal',False,lambda g:(lambda e:(g.remove((e,OA.hasSource,None)),g.add((e,OA.hasSource,Literal('x')))))(ev(g,sup)))
case('N10','Whole-resource flag added alongside a selector',False,lambda g:(lambda e:(g.add((e,OA.hasSelector,URIRef(str(e)+'/sel2'))),g.add((e,KDC.wholeResource,Literal(True))),g.remove((e,KDC.wholeResource,None)) if False else None))(ev(g,mp)))
case('N11','Second object added to an assertion',False,lambda g:g.add((sup,RDF.object,Literal('second'))))
case('N12','Review-history link removed',False,lambda g:g.remove((sup,KDC.review,cur(g,sup))))
case('N13','Second status added',False,lambda g:g.add((sup,KDC.status,KDC.disputed)))
case('N14','Status outside the vocabulary (inconclusive)',False,lambda g:(g.remove((dis,KDC.status,None)),g.add((dis,KDC.status,KDC.inconclusive))))
case('N15','Origin outside the vocabulary',False,lambda g:(g.remove((sup,KDC.assertionOrigin,None)),g.add((sup,KDC.assertionOrigin,KDC.guess))))
case('N16','Model proposal without its extraction run',False,lambda g:g.remove((mp,PROV.wasGeneratedBy,None)))
case('N17','Model proposal without a quotation check',False,lambda g:g.remove((ev(g,mp),KDC.quoteFoundExact,None)))
case('N18','Extraction run without a model identifier',False,lambda g:g.remove((run,KDC.modelIdentifier,None)))
case('N19','Snapshot digest that is not a SHA-256 value',False,lambda g:(g.remove((snap,KDC.sha256,None)),g.add((snap,KDC.sha256,Literal('abc123')))))
csv.writer(open(_os.path.join(ROOT,'validation','fixtures_v3_results.csv'),'w',newline='',encoding='utf-8')).writerows([['Case','Fixture or change','Expected','Observed','Result nodes','Check']]+rows)
print('ALL PASS' if all(r[-1]=='PASS' for r in rows) else 'SOME FAIL')
