"""R2 baseline: repeatable but unqualified values. Persons carry every attested form; records link to persons;
entity properties keep every stated value. No status, source, evidence, role label or review."""
import sys,collections
from rdflib import Graph,Namespace,RDF,Literal,URIRef
from rdflib.namespace import SKOS,RDFS,FOAF
K=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/'); D=Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/data/'); PROV=Namespace('http://www.w3.org/ns/prov#')
A=Graph().parse(sys.argv[1]); R=Graph()
for p,n in (('kdc',K),('d',D),('skos',SKOS)): R.bind(p,n)
for s in A.subjects(RDF.type,K.Record):
    for o in A.objects(s,Namespace('http://purl.org/dc/terms/').title): R.add((s,Namespace('http://purl.org/dc/terms/').title,o))
for a in A.subjects(RDF.type,K.Assertion):
    p=A.value(a,RDF.predicate)
    if p==K.refersTo:
        n=A.value(a,RDF.subject); person=A.value(a,RDF.object)
        rec=A.value(n,RDF.subject); form=A.value(n,RDF.object); np=A.value(n,RDF.predicate)
        R.add((person,RDF.type,FOAF.Person)); R.add((person,SKOS.altLabel,form)); R.add((rec,np,person))
    elif '/rq2/' in str(a):
        k=str(a).split('/K')[1].split('_')[0]
        s=A.value(a,RDF.subject)
        if '/record/' in str(s): s=D[f'r2entity/K{k}']          # entity-level description: one subject per group
        lab=str(A.value(a,K.attributeLabel)); val=A.value(a,K.valueAsWritten) or A.value(a,RDF.object)
        prop=K[f'r2prop/K{k}']                                    # one property per disagreement group
        if (prop,RDFS.label,None) not in R: R.add((prop,RDFS.label,Literal(lab.split('(')[0].strip())))
        R.add((s,prop,Literal(str(val))))
R.serialize(sys.argv[2],format='turtle'); print('R2 triples',len(R))
P="PREFIX skos:<http://www.w3.org/2004/02/skos/core#> PREFIX rdfs:<http://www.w3.org/2000/01/rdf-schema#> PREFIX d:<https://hwany1458.github.io/korean-diaspora-kg/kdc/data/> "
q=lambda s:list(R.query(P+s))
cq1f=q("SELECT DISTINCT ?f WHERE { <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/person/P001> skos:altLabel ?f }"); cq1r=q("SELECT DISTINCT ?r WHERE { ?r ?p <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/person/P001> . FILTER(?p != skos:altLabel) }")
cq2=q("SELECT DISTINCT ?f WHERE { ?a skos:altLabel ?f . ?b skos:altLabel ?f . FILTER(?a != ?b) }")
cq4=q("SELECT ?l ?v WHERE { <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/org/willows> ?pp ?v . ?pp rdfs:label ?l . FILTER(?pp IN (<https://hwany1458.github.io/korean-diaspora-kg/kdc/r2prop/K28>,<https://hwany1458.github.io/korean-diaspora-kg/kdc/r2prop/K32>)) }")
cq5=q("SELECT ?s ?pp (COUNT(DISTINCT ?v) AS ?n) WHERE { ?s ?pp ?v . ?pp rdfs:label ?l } GROUP BY ?s ?pp HAVING (COUNT(DISTINCT ?v) > 1)")
print('CQ1 forms',len(cq1f),'records',len(cq1r)); print('CQ2 strings',len(cq2),[str(x[0]) for x in cq2])
print('CQ4',len(cq4),[(str(l),str(v)) for l,v in cq4]); print('CQ5 multi-valued properties',len(cq5))
for r in cq5: print('  ',str(r[0]).split('/data/')[-1],str(r[1]).split('/')[-1],r[2])
