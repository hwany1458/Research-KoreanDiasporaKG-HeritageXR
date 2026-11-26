"""Map an extraction run (extractions.jsonl + run_manifest.json) into model-proposal assertions (Section 4.4).
usage: python map_extraction.py RUN_DIR RUN_ID OUT.ttl
Nothing is resolved: names are not linked to persons, places not to place nodes, dates not normalized."""
import sys, json, re, hashlib, os
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, PROV, XSD, DCTERMS
KDC = Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/'); D = Namespace('https://hwany1458.github.io/korean-diaspora-kg/kdc/data/'); OA = Namespace('http://www.w3.org/ns/oa#')
run_dir, run_id, out = sys.argv[1], sys.argv[2], sys.argv[3]
_raw = open(os.path.join(run_dir, 'run_manifest.json'), encoding='utf-8').read()
try:
    man = json.loads(_raw)
except ValueError:                               # the first run's manifest holds one JSON line per launch (test, then full run)
    man = [json.loads(l) for l in _raw.splitlines() if l.strip()][-1]
G = Graph()
for p, n in (('kdc', KDC), ('d', D), ('oa', OA), ('prov', PROV), ('dcterms', DCTERMS)): G.bind(p, n)
model = man['model']
agent = D[f'agent/model/{model}']
G.add((agent, RDF.type, PROV.SoftwareAgent)); G.add((agent, RDFS.label, Literal(model)))
run = D[f'extraction-run/{run_id}']
for t in (PROV.Activity, KDC.ExtractionRun): G.add((run, RDF.type, t))
G.add((run, PROV.wasAssociatedWith, agent)); G.add((run, KDC.modelIdentifier, Literal(model)))
G.add((run, KDC.instructionsDigest, Literal(man['system_prompt_sha256']))); G.add((run, KDC.schemaDigest, Literal(man['tool_schema_sha256'])))
G.add((run, PROV.startedAtTime, Literal(man['started_at'], datatype=XSD.dateTime))); G.add((run, PROV.endedAtTime, Literal(man['finished_at'], datatype=XSD.dateTime)))
G.add((run, KDC.samplingSettings, Literal(man.get('sampling', ''))))

KIN = re.compile(r'\b(son|daughter|wife|husband|father|mother|brother|sister|sibling|child|children|parent|married|spouse|grand\w*|nephew|niece|uncle|aunt|cousin)\b|아들|딸|아내|남편|부인|아버지|어머니|형|동생|누나|언니|오빠|자녀|부부|결혼|혼인|손자|손녀', re.I)
RESID = re.compile(r'\b(lived|lives|living|live|moved|move|settled|settle|resided|reside|residence|immigrated)\b|거주|이주|정착|살았|이사', re.I)
def name_pred(role):
    r = (role or '').lower()
    if re.search(r'interviewee|narrator|피면담|구술', r): return KDC.hasNarrator
    if re.search(r'author|compiler|creator|writer|저자|편찬|집필|작성', r): return DCTERMS.creator
    if re.search(r'interviewer|photographer|producer|donor|contributor|면담자|촬영|제작|기증', r): return DCTERMS.contributor
    if re.search(r'depict|pictured|shown|사진 속', r): return KDC.depicts
    if re.search(r'subject|주제|표제', r): return KDC.isAbout
    return KDC.mentions
n = 0
for line in open(os.path.join(run_dir, 'extractions.jsonl'), encoding='utf-8'):
    d = json.loads(line)
    if d.get('status') != 'ok':
        continue
    iid = d['item_id']; rec = D[f'record/{iid}']
    snap = D[f'snapshot/{run_id}/{iid}']
    G.add((snap, RDF.type, KDC.Snapshot)); G.add((snap, KDC.snapshotOf, rec)); G.add((rec, RDF.type, KDC.Record))
    G.add((snap, KDC.sha256, Literal(d.get('sha256') or d.get('snapshot_txt_sha256'))))
    G.add((snap, KDC.retrievedAt, Literal(d.get('fetched_at') or man['started_at'], datatype=XSD.dateTime)))
    G.add((run, PROV.used, snap))
    for kind, L in d['result'].items():
        for e in L:
            n += 1
            a = D[f'assertion/model/{run_id}/{iid}/{n:05d}']
            for t in (KDC.Assertion, RDF.Statement, PROV.Entity): G.add((a, RDF.type, t))
            G.add((a, KDC.assertionOrigin, KDC.modelProposal)); G.add((a, KDC.status, KDC.unreviewed))
            G.add((a, PROV.wasGeneratedBy, run)); G.add((a, PROV.wasDerivedFrom, rec))
            ev = URIRef(str(a) + '/evidence'); sel = URIRef(str(ev) + '/sel')
            G.add((a, KDC.evidence, ev)); G.add((ev, RDF.type, OA.SpecificResource)); G.add((ev, OA.hasSource, snap))
            G.add((ev, OA.hasSelector, sel)); G.add((sel, RDF.type, OA.TextQuoteSelector)); G.add((sel, OA.exact, Literal(e.get('quote') or '')))
            G.add((ev, KDC.quoteFoundExact, Literal(bool(e.get('quote_found_exact')))))
            G.add((ev, KDC.quoteFoundAfterNFC, Literal(bool(e.get('quote_found_after_nfc')))))
            if 'value_in_text' in e: G.add((ev, KDC.valueInText, Literal(bool(e['value_in_text']))))
            if kind == 'person_names':
                s, p, o, lab = rec, name_pred(e.get('role_as_written')), Literal(e.get('name_as_written') or ''), e.get('role_as_written')
            elif kind == 'dates':
                s, p, o, lab = rec, KDC.datedEvent, Literal(e.get('date_as_written') or ''), e.get('event_or_field_label')
                if e.get('about'): G.add((a, KDC.aboutAsWritten, Literal(e['about'])))
            elif kind == 'places':
                rel = e.get('relation_as_written') or ''
                s, p, o, lab = rec, (KDC.residedAt if RESID.search(rel) else KDC.associatedWithPlace), Literal(e.get('place_as_written') or ''), rel
                if e.get('about'): G.add((a, KDC.aboutAsWritten, Literal(e['about'])))
            elif kind == 'relations':
                rel = e.get('relation_as_written') or ''
                s, p, o, lab = rec, (KDC.kinOf if KIN.search(rel) else KDC.describedAs), Literal(e.get('object_as_written') or ''), rel
                G.add((a, KDC.subjectAsWritten, Literal(e.get('subject_as_written') or '')))
            else:   # identity statement: a person hypothesis and two refersTo assertions, one from each name form
                h = hashlib.md5((iid + (e.get('name_a') or '') + (e.get('name_b') or '')).encode()).hexdigest()[:10]
                person = D[f'person/hypothesis/{run_id}/{h}']; G.add((person, RDF.type, KDC.PersonHypothesis))
                for side, nm in (('a', e.get('name_a') or ''), ('b', e.get('name_b') or '')):
                    nf = D[f'nameform/{run_id}/{h}/{side}']; G.add((nf, RDF.type, KDC.NameForm)); G.add((nf, KDC.writtenForm, Literal(nm)))
                    b = a if side == 'a' else URIRef(str(a) + '/b')
                    if side == 'b':
                        for t in (KDC.Assertion, RDF.Statement, PROV.Entity): G.add((b, RDF.type, t))
                        G.add((b, KDC.assertionOrigin, KDC.modelProposal)); G.add((b, KDC.status, KDC.unreviewed))
                        G.add((b, PROV.wasGeneratedBy, run)); G.add((b, PROV.wasDerivedFrom, rec)); G.add((b, KDC.evidence, ev))
                    G.add((b, RDF.subject, nf)); G.add((b, RDF.predicate, KDC.refersTo)); G.add((b, RDF.object, person))
                continue
            G.add((a, RDF.subject, s)); G.add((a, RDF.predicate, p)); G.add((a, RDF.object, o))
            if lab: G.add((a, KDC.sourceRoleLabel, Literal(lab)))
G.serialize(out, format='turtle')
print(run_id, 'entries', n, 'triples', len(G))
