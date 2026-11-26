"""Rebuild of the corpus graph from the Oct-1 package graph + later decisions.
usage: python build_v3.py OUTDIR [--human] [--orphans] [--disputedY] [--rq2v3]"""
import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import sys, re, json, collections, hashlib, os, copy
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, DCTERMS, PROV, SKOS, XSD, FOAF
OUT=sys.argv[1]; FL=set(sys.argv[2:]); os.makedirs(OUT,exist_ok=True)
PKG=os.path.join(ROOT,'graph','2026-10-01')
KDC=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/'); D=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/data/')
OA=Namespace('http://www.w3.org/ns/oa#'); DC=Namespace('http://purl.org/dc/elements/1.1/')
A=Graph().parse(f'{PKG}/v2_assertions.ttl'); V=Graph().parse(f'{PKG}/v2_materialized.ttl'); F=Graph().parse(f'{PKG}/v2_flat_dc.ttl')
for g in (A,V,F):
    for p,n in (('kdc',KDC),('d',D),('oa',OA),('prov',PROV),('dcterms',DCTERMS),('dc',DC),('skos',SKOS),('foaf',FOAF)): g.bind(p,n)
J=json.load(open(os.path.join(ROOT,'data','oct1.json'),encoding='utf-8')); H={int(k):v for k,v in json.load(open(os.path.join(ROOT,'data','human81.json'),encoding='utf-8')).items()}
T_REVIEW=Literal('2026-09-30T00:00:00+09:00',datatype=XSD.dateTime); T_HUMAN=Literal('2026-10-21T00:00:00+09:00',datatype=XSD.dateTime)
VER={k:D[f'agent/{k}'] for k in ('claude-pass','gpt-pass','adjudication')}
if '--human' in FL:
    VER['author']=D['agent/author']; A.add((VER['author'],RDF.type,PROV.Agent)); A.add((VER['author'],RDFS.label,Literal('Human review by the authors')))
# ---------------- strip name/identity layer, persons
def strip_assertion(a):
    for rv in list(A.objects(a,KDC.review)): A.remove((rv,None,None))
    for ev in list(A.objects(a,KDC.evidence)):
        for s in list(A.objects(ev,OA.hasSelector)): A.remove((s,None,None))
        A.remove((ev,None,None))
    A.remove((a,None,None))
for a in list(A.subjects(RDF.type,KDC.Assertion)):
    if re.search(r'/assertion/(name|identity)/',str(a)): strip_assertion(a)
for p in list(A.subjects(RDF.type,FOAF.Person)): A.remove((p,None,None))
for s,p,o in list(V):
    if '/record/' in str(s) and '/person/' in str(o): V.remove((s,p,o))
for s,p,o in list(F):
    if (str(s).startswith(str(D['flat/'])) and p in (DC.creator,DC.subject)) or (str(s).startswith(str(D['flatEntity/person/'])) and p==DC.title): F.remove((s,p,o))
# ---------------- mentions with later decisions
ment=copy.deepcopy(J['mentions'])
FORMFIX={472:'MelvaMoline',481:'Dorothy Bok Yuen Park-Kataoka'} if '--human' in FL else {}
for m in ment:
    if m['row'] in FORMFIX: m['form']=FORMFIX[m['row']]
    if '--human' in FL and m['row']==485: m['identity']='disputed'
    h=H.get(m['row']) if '--human' in FL else None
    m['h']=h
    if '--disputedY' in FL and h and h['ident']=='Y' and m['identity']=='disputed': m['identity']='supported'; m['dY']=True
# variant codes (rq1_code logic) on the updated mentions
json.dump(dict(mentions=ment,persons=J['persons'],records=J['records']),open(f'{OUT}/mentions.json','w'),ensure_ascii=False,indent=1)
os.environ['KDC_DATA']=f'{OUT}/mentions.json'; sys.path.insert(0,os.path.join(ROOT,'scripts','rq1'))
import rq1_code; from rq1_code import codes, multi
items=J['records']
def evidence(a,item,quote):
    h=hashlib.md5((str(a)+(quote or '')).encode()).hexdigest()[:12]; ev=D['evidence/'+h]
    A.add((a,KDC.evidence,ev)); A.add((ev,RDF.type,OA.SpecificResource)); A.add((ev,OA.hasSource,URIRef(items[item]['url'])))
    if quote:
        s=URIRef(str(ev)+'/sel'); A.add((ev,OA.hasSelector,s)); A.add((s,RDF.type,OA.TextQuoteSelector)); A.add((s,OA.exact,Literal(quote)))
    else: A.add((ev,KDC.wholeResource,Literal(True)))
def review(a,agent,outcome,rationale,current=False,tag='',when=None):
    rv=URIRef(str(a)+f'/review/{tag or agent}')
    A.add((rv,RDF.type,PROV.Activity)); A.add((rv,PROV.used,a)); A.add((rv,PROV.wasAssociatedWith,VER[agent]))
    A.add((rv,PROV.endedAtTime,when or T_REVIEW)); A.add((rv,KDC.outcome,KDC[outcome])); A.add((rv,KDC.rationale,Literal(rationale or outcome)))
    A.add((a,KDC.review,rv))
    if current: A.add((a,KDC.currentReview,rv))
def assertion(aid,s,p,o,origin,status,item,quote,label=None):
    a=D[f'assertion/{aid}']
    for t in (KDC.Assertion,RDF.Statement,PROV.Entity): A.add((a,RDF.type,t))
    A.add((a,RDF.subject,s)); A.add((a,RDF.predicate,p)); A.add((a,RDF.object,o))
    A.add((a,KDC.assertionOrigin,KDC[origin])); A.add((a,KDC.status,KDC[status])); A.add((a,PROV.wasDerivedFrom,D[f'record/{item}']))
    if label: A.add((a,KDC.sourceRoleLabel,Literal(label)))
    evidence(a,item,quote); return a
def origin_of(item): return 'catalogImport' if items[item]['tier']==1 else 'publishedDescription'
# persons
used={m['gold'] for m in ment}
for pid,v in J['persons'].items():
    if '--orphans' in FL and pid not in used: continue
    u=D[f'person/{pid}']; A.add((u,RDF.type,FOAF.Person))
    if v['single']: A.add((u,KDC.singleAttestation,Literal(True)))
    if v['ko']: A.add((u,SKOS.prefLabel,Literal(v['ko'],lang='ko')))
    if v['en']: A.add((u,SKOS.prefLabel,Literal(v['en'],lang='en')))
    if not v['single']: F.add((D[f'flatEntity/person/{pid}'],DC.title,Literal(v['en'] or v['ko'])))
YN={'Y':'support','N':'reject'}
stat=collections.Counter()
for m in ment:
    item=m['item']; pid=m['gold']; p=URIRef(m['pred']); h=m['h']
    a=assertion(f'name/R{m["row"]:04d}',D[f'record/{item}'],p,Literal(m['form']),origin_of(item),'supported',item,m['quote'])
    A.add((a,KDC.script,Literal(m['script']))); A.add((a,KDC.fieldAsRecorded,Literal(m['field'])))
    for c in (codes(pid,m['form']) if pid in multi else []): A.add((a,KDC.variantType,KDC[f'variant/{c}']))
    if m['claude']: review(a,'claude-pass',m['claude'],'form checked against source',tag='claude')
    if m['gpt']: review(a,'gpt-pass',m['gpt'],'form checked against source',tag='gpt')
    formrev = h and (h['form']=='Y' or (h['form']=='N' and m['row'] in FORMFIX))
    review(a,'adjudication','support',f'final form = {m["form"]}; agreement: {m["agree"]}',current=not formrev,tag='final')
    if formrev: review(a,'author','support','human review: form as printed'+(f' (corrected to "{m["form"]}")' if m['row'] in FORMFIX else ''),current=True,tag='author',when=T_HUMAN); stat['author-form']+=1
    elif m['human']=='Y': A.add((a,KDC.needsHumanReview,Literal(True))); stat['flag']+=1
    A.add((a,KDC.verificationAgreement,Literal(m['agree'])))
    st=m['identity']; stat[st]+=1
    b=assertion(f'identity/R{m["row"]:04d}',a,KDC.refersTo,D[f'person/{pid}'],'interpretation',st,item,None)
    identrev = bool(h and h['ident'] in ('Y','?') and st!='unreviewed')
    if st!='unreviewed' or (h and h['ident'] in ('Y','?') and m.get('dY')):
        orig=[x for x in J['mentions'] if x['row']==m['row']][0]['identity']
        if orig!='unreviewed':
            review(b,'adjudication','support' if orig=='supported' else 'uncertain','identity rule (§3.3)',current=not identrev,tag='final')
    if identrev:
        review(b,'author','support' if h['ident']=='Y' else 'uncertain','human review: identity in context',current=True,tag='author',when=T_HUMAN); stat['author-ident']+=1
    F.add((D[f'flat/{item}'],DC.creator if p in (DCTERMS.creator,DCTERMS.contributor) else DC.subject,Literal(m['form'])))
    if st=='supported': V.add((D[f'record/{item}'],p,D[f'person/{pid}']))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rq2_part.py'),encoding='utf-8').read())
pref=OUT+'/'
A.serialize(pref+'v3_assertions.ttl',format='turtle'); V.serialize(pref+'v3_materialized.ttl',format='turtle'); F.serialize(pref+'v3_flat_dc.ttl',format='turtle')
nrev=len(set(A.subjects(RDF.type,PROV.Activity)))
print('A',len(A),'V',len(V),'F',len(F),'reviews',nrev,'persons',len(set(A.subjects(RDF.type,FOAF.Person))),'assertions',len(set(A.subjects(RDF.type,KDC.Assertion))),dict(stat))
