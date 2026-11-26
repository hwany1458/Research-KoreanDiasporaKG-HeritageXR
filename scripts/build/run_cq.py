import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import json, openpyxl
from rdflib import Graph
from pyshacl import validate
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
import sys
GD = sys.argv[1] if len(sys.argv) > 1 else _os.path.join(ROOT, 'graph')
A = Graph().parse(_os.path.join(GD, 'v3_assertions.ttl')); V = Graph().parse(_os.path.join(GD, 'v3_materialized.ttl')); F = Graph().parse(_os.path.join(GD, 'v3_flat_dc.ttl'))
P = """PREFIX kdc:<https://hwany1458.github.io/korean-diaspora-kg/kdc/> PREFIX d:<https://hwany1458.github.io/korean-diaspora-kg/kdc/data/> PREFIX prov:<http://www.w3.org/ns/prov#> PREFIX oa:<http://www.w3.org/ns/oa#>
PREFIX rdf:<http://www.w3.org/1999/02/22-rdf-syntax-ns#> PREFIX rdfs:<http://www.w3.org/2000/01/rdf-schema#> PREFIX dc:<http://purl.org/dc/elements/1.1/> PREFIX dcterms:<http://purl.org/dc/terms/>
"""
NAME = "?n a kdc:Assertion ; rdf:subject ?rec ; rdf:object ?name ; kdc:script ?script . ?i rdf:subject ?n ; rdf:predicate kdc:refersTo ; rdf:object ?p ; kdc:status ?ist ."
CQ = [
 ('CQ1', 'RQ1', 'Which written forms are attributed to Ahn Chang Ho (P001), in which sources and scripts?',
  P + f"SELECT DISTINCT ?name ?script ?rec ?ist WHERE {{ {NAME} FILTER(?p = <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/person/P001>) }} ORDER BY ?name", None),
 ('CQ2', 'RQ1', 'Which identical strings refer to different people?',
  P + f"SELECT ?name (GROUP_CONCAT(DISTINCT STR(?p);separator=' | ') AS ?persons) WHERE {{ {NAME} }} GROUP BY ?name HAVING (COUNT(DISTINCT ?p) > 1)",
  P + "SELECT ?name (COUNT(DISTINCT ?rec) AS ?records) WHERE { ?rec dc:subject|dc:creator ?name } GROUP BY ?name HAVING (COUNT(DISTINCT ?rec) > 1)"),
 ('CQ3', 'RQ1·RQ2b', 'Which forms reflect a surname changed by marriage or family reconstitution, and where?',
  P + f"SELECT DISTINCT ?p ?name ?type ?rec WHERE {{ {NAME} ?n kdc:variantType ?type . FILTER(?type IN (<https://hwany1458.github.io/korean-diaspora-kg/kdc/variant/MA>, <https://hwany1458.github.io/korean-diaspora-kg/kdc/variant/FA>)) }} ORDER BY ?p ?name", None),
 ('CQ4', 'RQ2a', 'Which event does each source attach to each date for the Willows school?',
  P + "SELECT ?value ?role ?rec ?quote WHERE { ?a rdf:subject <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/org/willows> ; rdf:predicate kdc:datedEvent ; rdf:object ?value ; prov:wasDerivedFrom ?rec ; kdc:status kdc:supported . OPTIONAL { ?a kdc:sourceRoleLabel ?role } OPTIONAL { ?a kdc:evidence/oa:hasSelector/oa:exact ?quote } } ORDER BY ?value",
  P + "SELECT ?prop ?value WHERE { <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/flatEntity/org/willows> ?pp ?value . ?pp rdfs:label ?prop . FILTER(CONTAINS(LCASE(?prop),'found') || CONTAINS(LCASE(?prop),'clos')) }"),
 ('CQ5', 'RQ2c', 'Which properties carry conflicting values, and which source states each?',
  P + "SELECT ?d ?verdict (COUNT(DISTINCT ?o) AS ?values) (COUNT(DISTINCT ?rec) AS ?sources) WHERE { ?d a kdc:Disagreement ; kdc:verdict ?verdict ; prov:hadMember ?a . FILTER(?verdict IN ('확인','다름')) ?a rdf:object ?o ; prov:wasDerivedFrom ?rec ; kdc:status kdc:supported . } GROUP BY ?d ?verdict ORDER BY ?d",
  P + "SELECT (COUNT(*) AS ?conflicts) WHERE { ?s ?pp ?v1, ?v2 . ?pp rdfs:label ?l . FILTER(?v1 != ?v2) }"),
 ('CQ6', 'Provenance', 'What can be said about Helen Lee Ahn (P002) using only statements on which both verification passes agreed?',
  P + "SELECT DISTINCT ?kind ?value ?rec WHERE { { " + NAME + " FILTER(?p = <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/person/P002>) ?n kdc:verificationAgreement '일치' . BIND(?n AS ?a) BIND('name form' AS ?kind) BIND(?name AS ?value) } UNION { ?a rdf:subject <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/person/P002> ; kdc:attributeLabel ?kind ; rdf:object ?value ; prov:wasDerivedFrom ?rec ; kdc:status kdc:supported . ?a kdc:review/prov:wasAssociatedWith <https://hwany1458.github.io/korean-diaspora-kg/kdc/data/agent/gpt-pass> . } } ORDER BY ?kind", None),
]
NOTE = {'CQ1': None, 'CQ2': 'Flat DC can count strings that recur across records but cannot say whether they denote one person or several.',
        'CQ3': 'Flat DC has no place to record why a form differs: not answerable.', 'CQ4': 'Single-valued entity description keeps one date per property; role words and sources are lost.',
        'CQ5': 'With one value per property, no conflict is visible.', 'CQ6': 'Flat DC records no verification status: not answerable.'}
out = openpyxl.Workbook(); ws = out.active; ws.title = 'CQ summary'
ws.append(['CQ', 'RQ', 'Question', 'Assertion graph: rows', 'Flat DC: rows', 'Flat DC limitation', 'SPARQL (assertion graph)', 'SPARQL (flat DC)'])
res = {}
for cid, rq, q, sa, sf in CQ:
    ra = list(A.query(sa)); rf = list(F.query(sf)) if sf else None; note = NOTE[cid]
    if cid == 'CQ1':
        forms = {str(x[0]) for x in ra}; best = (None, [])
        for fm in forms:
            hit = list(F.query(P + 'SELECT DISTINCT ?name ?rec WHERE { ?rec dc:subject|dc:creator ?name . FILTER(STR(?name)=%s) }' % json.dumps(fm)))
            if len(hit) > len(best[1]): best = (fm, hit)
        rf = best[1]; sf = '# best single string: ' + best[0]
        note = f'No identity statements: the most favourable single string ("{best[0]}") retrieves {len(rf)} of {len(ra)} rows.'
    res[cid] = (ra, rf)
    flat = ('not answerable' if rf is None else (int(rf[0][0]) if cid == 'CQ5' else len(rf)))
    ws.append([cid, rq, q, len(ra), flat, note, sa.replace(P, ''), (sf or '').replace(P, '')])
    d = out.create_sheet(cid); d.append([str(v) for v in ra[0].labels] if ra else ['no rows'])
    for row in ra: d.append([str(x).replace('https://hwany1458.github.io/korean-diaspora-kg/kdc/data/', '').replace('https://hwany1458.github.io/korean-diaspora-kg/kdc/', 'kdc:') if x is not None else '' for x in row])
    if rf is not None:
        d.append([]); d.append(['— flat DC —'])
        for row in rf: d.append([str(x).replace('https://hwany1458.github.io/korean-diaspora-kg/kdc/data/', '') for x in row])
    for i in range(1, 6): d.column_dimensions[get_column_letter(i)].width = 42
st = out.create_sheet('graph statistics'); q = lambda s, g=A: list(g.query(P + s))
st.append(['Item', 'Value'])
rows = [('Triples: assertion layer', len(A)), ('Triples: materialized view (supported only)', len(V)), ('Triples: flat Dublin Core', len(F))]
for lab, s in [('Records', 'SELECT (COUNT(*) AS ?n) WHERE {?x a kdc:Record}'), ('Persons', 'SELECT (COUNT(*) AS ?n) WHERE {?x a <http://xmlns.com/foaf/0.1/Person>}'),
               ('Assertions (all)', 'SELECT (COUNT(*) AS ?n) WHERE {?x a kdc:Assertion}'),
               ('  name-form assertions', 'SELECT (COUNT(*) AS ?n) WHERE {?x a kdc:Assertion ; kdc:script ?s}'),
               ('  identity assertions', 'SELECT (COUNT(*) AS ?n) WHERE {?x rdf:predicate kdc:refersTo}'),
               ('  identity: supported', 'SELECT (COUNT(*) AS ?n) WHERE {?x rdf:predicate kdc:refersTo ; kdc:status kdc:supported}'),
               ('  identity: disputed (unresolved)', 'SELECT (COUNT(*) AS ?n) WHERE {?x rdf:predicate kdc:refersTo ; kdc:status kdc:disputed}'),
               ('  identity: unreviewed', 'SELECT (COUNT(*) AS ?n) WHERE {?x rdf:predicate kdc:refersTo ; kdc:status kdc:unreviewed}'),
               ('  RQ2 assertions', 'SELECT (COUNT(*) AS ?n) WHERE {?x a kdc:Assertion ; kdc:attributeLabel ?l}'),
               ('Review activities', 'SELECT (COUNT(*) AS ?n) WHERE {?x a prov:Activity}'),
               ('Evidence references with text-quote selector', 'SELECT (COUNT(*) AS ?n) WHERE {?x oa:hasSelector ?s}'),
               ('Evidence references (whole resource)', 'SELECT (COUNT(*) AS ?n) WHERE {?x kdc:wholeResource true}'),
               ('Disagreements', 'SELECT (COUNT(*) AS ?n) WHERE {?x a kdc:Disagreement}'),
               ('Assertions flagged for human review', 'SELECT (COUNT(*) AS ?n) WHERE {?x kdc:needsHumanReview true}')]:
    rows.append((lab, int(q(s)[0][0])))
for r in rows: st.append(list(r))
st.append([]); st.append(['Relation type (rdf:predicate)', 'Assertions'])
for r in q('SELECT ?p (COUNT(?a) AS ?n) WHERE {?a a kdc:Assertion ; rdf:predicate ?p} GROUP BY ?p ORDER BY DESC(?n)'):
    st.append([str(r[0]).replace('https://hwany1458.github.io/korean-diaspora-kg/kdc/', 'kdc:').replace('http://purl.org/dc/terms/', 'dcterms:'), int(r[1])])
st.append([]); st.append(['Materialized predicate', 'Triples'])
for r in q('SELECT ?p (COUNT(*) AS ?n) WHERE {?s ?p ?o} GROUP BY ?p ORDER BY DESC(?n)', V):
    st.append([str(r[0]).replace('https://hwany1458.github.io/korean-diaspora-kg/kdc/', 'kdc:').replace('http://purl.org/dc/terms/', 'dcterms:'), int(r[1])])
c, _, t = validate(A, shacl_graph=Graph().parse(_os.path.join(ROOT, 'shapes', 'shapes_v2.ttl')), inference='none', advanced=True)
st.append([]); st.append(['SHACL (shapes_v2.ttl)', f'conforms={c}'])
st.column_dimensions['A'].width = 48; st.column_dimensions['B'].width = 20
for s in out.worksheets:
    for cc in s[1]: cc.font = Font(bold=True); cc.fill = PatternFill('solid', fgColor='DDEBF7')
for col, wd in zip('ABCDEFGH', (6, 9, 50, 12, 12, 60, 70, 50)): ws.column_dimensions[col].width = wd
for r in ws.iter_rows():
    for cc in r: cc.alignment = Alignment(wrap_text=True, vertical='top')
out.save(_os.path.join(GD, 'cq.xlsx'))
for cid in res: print(cid, len(res[cid][0]), None if res[cid][1] is None else (res[cid][1][0][0] if cid == 'CQ5' else len(res[cid][1])))
for r in st.iter_rows(values_only=True): print(r)
