"""Oct-1 KG package (v2_assertions.ttl) -> mentions_oct1.json, persons, records, rq2 statements."""
import json,re,sys
from rdflib import Graph,Namespace,RDF,Literal
from rdflib.namespace import SKOS,RDFS,DCTERMS,PROV
K=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/'); D='https://hwany1458.github.io/korean-diaspora-kg/kdc/data/'
OA=Namespace('http://www.w3.org/ns/oa#')
g=Graph().parse(sys.argv[1])
def loc(u): return str(u).replace(D,'')
ment=[]
for a in g.subjects(RDF.type,K.Assertion):
    m=re.match(r'assertion/name/R(\d+)$',loc(a))
    if not m: continue
    row=int(m.group(1))
    item=loc(g.value(a,RDF.subject)).split('/')[-1]
    form=str(g.value(a,RDF.object)); pred=str(g.value(a,RDF.predicate))
    ident=D+f'assertion/identity/R{row:04d}'
    from rdflib import URIRef
    b=URIRef(ident); pid=loc(g.value(b,RDF.object)).split('/')[-1]; st=str(g.value(b,K.status)).split('/')[-1]
    revs={}
    for rv in g.objects(a,K.review):
        revs[str(rv).split('/review/')[-1]]=str(g.value(rv,K.outcome)).split('/')[-1]
    ev=g.value(a,K.evidence); sel=g.value(ev,OA.hasSelector) if ev else None
    quote=str(g.value(sel,OA.exact)) if sel else None
    ment.append(dict(row=row,item=item,form=form,pred=pred,script=str(g.value(a,K.script)),field=str(g.value(a,K.fieldAsRecorded)),
        agree=str(g.value(a,K.verificationAgreement) or ''),human='Y' if g.value(a,K.needsHumanReview) else None,
        gold=pid,identity=st,claude=revs.get('claude'),gpt=revs.get('gpt'),quote=quote,
        variant=sorted(str(v).split('/')[-1] for v in g.objects(a,K.variantType))))
ment.sort(key=lambda m:m['row'])
persons={}
for p in g.subjects(RDF.type,Namespace('http://xmlns.com/foaf/0.1/').Person):
    labs={(l.language or ''):str(l) for l in g.objects(p,SKOS.prefLabel)}
    persons[loc(p).split('/')[-1]]=dict(ko=labs.get('ko'),en=labs.get('en'),single=bool(g.value(p,K.singleAttestation)))
recs={}
for r in g.subjects(RDF.type,K.Record):
    recs[loc(r).split('/')[-1]]=dict(title=str(g.value(r,DCTERMS.title)),publisher=str(g.value(r,DCTERMS.publisher)),media=str(g.value(r,K.mediaType)),
      tier=int(g.value(r,K.tier)),cluster=str(g.value(r,K.cluster)),url=str(g.value(r,K.sourceURL)))
json.dump(dict(mentions=ment,persons=persons,records=recs),open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
import collections
print(len(ment),len(persons),len(recs),collections.Counter(m['identity'] for m in ment),collections.Counter(m['agree'] for m in ment))
