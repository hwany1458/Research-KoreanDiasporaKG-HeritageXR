# ---------------- RQ2 layer (rebuilt from the Oct-1 statements, with later decisions)
import unicodedata
R=json.load(open(os.path.join(ROOT,'data','rq2_oct1.json'),encoding='utf-8')); rows=copy.deepcopy(R['rows']); dis={int(k):v for k,v in R['dis'].items()}
for a in list(A.subjects(RDF.type,KDC.Assertion)):
    if '/assertion/rq2/' in str(a): strip_assertion(a)
for d in list(A.subjects(RDF.type,KDC.Disagreement)): A.remove((d,None,None))
for pre in ('org/','place/','event/','work/'):
    for s in list(set(A.subjects())):
        if str(s).startswith(str(D[pre])): A.remove((s,None,None))
for s,p,o in list(V):
    if not ('/record/' in str(s) and '/person/' in str(o)): V.remove((s,p,o))
for s,p,o in list(F):
    if str(p).startswith(str(D['flatprop/'])) or str(s).startswith(str(D['flatprop/'])): F.remove((s,p,o))
SNAP=SNAPDIR
SNAPCHK=os.path.join(ROOT,'data','snapshot_checks.json')
RECORDED=json.load(open(SNAPCHK,encoding='utf-8')) if os.path.exists(SNAPCHK) else {}
NEWCHK={}
def norm(x): x=unicodedata.normalize('NFC',x or ''); x=re.sub(r'[“”]','"',re.sub(r"[‘’]","'",x)); return re.sub(r'\s+',' ',x).strip()
SECOND={8,9,11,12,13,16,30,31,32,33,34,43,44,46}
HUMAN_ITEMS={'A11','A18','A19','B11','B17','B18'}
T_SNAP=Literal('2026-10-25T00:00:00+09:00',datatype=XSD.dateTime); T_H2=Literal('2026-11-24T00:00:00+09:00',datatype=XSD.dateTime)
if '--rq2v3' in FL:
    VER['snapshot-check']=D['agent/snapshot-check']; A.add((VER['snapshot-check'],RDF.type,PROV.Agent)); A.add((VER['snapshot-check'],RDFS.label,Literal('Scripted character comparison with the stored page snapshot (SHA-256 recorded)')))
    if 'author' not in VER:
        VER['author']=D['agent/author']; A.add((VER['author'],RDF.type,PROV.Agent)); A.add((VER['author'],RDFS.label,Literal('Human review by the authors')))
    rows=[r for r in rows if r['k']!=45 and not (r['k']==11 and r['item']=='A09')]; dis.pop(45)
    for r in rows:
        if r['k']==44 and r['item']=='C01': r['val']='Murabayashi, Duk Hee Lee; Hahn, Jeewon; Lee, Woo Joo Janice; Oh, Hyun-Jee'; r['obj']=r['val']; r['quote']='Authors Murabayashi, Duk Hee Lee Hahn, Jeewon Lee, Woo Joo Janice Oh, Hyun-Jee'
        if r['k']==43 and r['item']=='C13' and (r['quote'] or '').startswith('Identifier:'): r['quote']='Identifier AM.014 (AM.014.01~M AM.014.09)'
        if r['k']==46 and r['item'] in ('C06','C07'): r['quote']='Date '+r['val']
        if r['k']==44 and r['item']=='C03': r['val']='Murabayashi, Duk Hee Lee; Sung, Vivian; Oh, Hyun-Jee'; r['obj']=r['val']; r['quote']='Authors Murabayashi, Duk Hee Lee Sung, Vivian Oh, Hyun-Jee'
    base=[r for r in rows if r['k']==44][0]; nmax=max(r['n'] for r in rows)
    for i,(it,val) in enumerate((('C02','Murabayashi, Duk Hee Lee; Lee, Chan'),('C04','Murabayashi, Duk Hee Lee'))):
        nr=copy.deepcopy(base); nr.update(item=it,n=nmax+1+i,val=val,obj=val,quote='Authors '+val.replace(';',''),subj=f'record/{it}',revs={})
        rows.append(nr)
    dis[44]['verdict']='충돌아님'
    dis[44]['comment']='ScholarSpace의 네 편찬 목록(C01–C04)은 각각 다른 편찬자를 적는다(C01 4인, C02 2인, C03 3인, C04 1인). 서로 다른 편찬물이므로 같은 대상에 대한 상충이 아니다. 2026-10-25 페이지 사본 대조로 C02·C04 "저자 필드 없음" 기록을 바로잡음.'
    dis[44]['type']='c3'
SUBJ={1:'person/P005',3:'person/P005',11:'person/P005',6:'person/P007',7:'person/P007',8:'person/P001',9:'person/P001',12:'person/P002',13:'person/P002',
 15:'person/P002',14:'person/P001',16:'person/P003',28:'org/willows',29:'org/willows',30:'org/willows',31:'org/willows',32:'org/willows',
 33:'work/van-bernard-1920',34:'work/aviation-field-1920',45:'event/korean-immigration-hawaii',48:'place/ahn-family-house'}
LAB={'org/willows':'Willows Korean Aviation School / 대한인비행가양성소','work/van-bernard-1920':"Willows Daily Journal article 'Van Bernard Sees Menace…'",
 'work/aviation-field-1920':"Willows Daily Journal article 'Koreans to Have Aviation Field'",'event/korean-immigration-hawaii':'Korean immigration to Hawaiʻi',
 'place/ahn-family-house':'Ahn Family House (USC)','place/riverside':'Riverside, California','place/los-angeles':'Los Angeles, California'}
TYP={'org':FOAF.Organization,'place':KDC.Place,'event':KDC.Event,'work':KDC.Work}
ks={r['k'] for r in rows}
for k,v in LAB.items():
    if k.startswith('event/') and 45 not in ks: continue
    A.add((D[k],RDFS.label,Literal(v))); A.add((D[k],RDF.type,TYP[k.split('/')[0]]))
for k,r in dis.items():
    d=D[f'disagreement/{k}']
    for t in (KDC.Disagreement,PROV.Collection): A.add((d,RDF.type,t))
    A.add((d,KDC.verdict,Literal(r['verdict']))); A.add((d,KDC.disagreementType,KDC[f'rq2/{r["type"]}']))
    A.add((d,RDFS.comment,Literal(r['comment']))); A.add((d,KDC.crossCheck,Literal(r['cross'])))
snapfail=[]; c2=collections.Counter()
for r in sorted(rows,key=lambda r:r['n']):
    k=r['k']; item=r['item']; s=D[r['subj']]; p=URIRef(r['pred'])
    o=URIRef(r['obj']) if r['obj_is_uri'] else Literal(r['val'])
    st=r['status']
    a=assertion(f'rq2/K{k}_{r["n"]:03d}',s,p,o,origin_of(item),st,item,r['quote'],label=r['role'])
    A.add((a,KDC.attributeLabel,Literal(r['prop'])))
    if p in (KDC.kinOf,KDC.residedAt): A.add((a,KDC.valueAsWritten,Literal(r['val'])))
    if st=='supported':
        sec=None
        if '--rq2v3' in FL and k in SECOND:
            if item in HUMAN_ITEMS: sec=('author','support','human review against the live page (2026-11-24)',T_H2)
            elif os.path.exists(SNAP+item+'.txt'):
                T=norm(open(SNAP+item+'.txt',encoding='utf-8').read())
                q=norm(r['quote']); v=norm(re.sub(r"\s*\(표기 그대로.*?\)",'',r['val']))
                parts=[x for x in re.split(r'\s*(?:…|\.\.\.)\s*',q) if len(x)>3]
                qv=(not q) or q in T or all(x in T for x in parts) or norm(q.replace('"','')) in norm(T.replace('"',''))
                vv=v in T or all(x.strip() in T for x in v.split(';')) or all(x in T for x in re.split(r'\s*…\s*',v) if x)
                if not (qv and vv): snapfail.append((k,item,r['val'][:50],qv,vv))
                sec=('snapshot-check','support' if (qv and vv) else 'uncertain','value and quote compared with the stored snapshot',T_SNAP)
                NEWCHK[f'K{k}_{r["n"]:03d}']=sec[1]
            elif f'K{k}_{r["n"]:03d}' in RECORDED:   # snapshots are not redistributed: use the recorded outcome
                sec=('snapshot-check',RECORDED[f'K{k}_{r["n"]:03d}'],'value and quote compared with the stored snapshot',T_SNAP)
        for tag,(oc,ra) in sorted(r['revs'].items()):
            agent={'claude':'claude-pass','gpt':'gpt-pass','final':'adjudication'}[tag]
            review(a,agent,oc,ra,current=(tag=='final' and not sec),tag=tag)
        if not r['revs']: review(a,'snapshot-check' if sec else 'adjudication','support','value from stored snapshot',current=not sec,tag='final') if False else None
        if sec: review(a,sec[0],sec[1],sec[2],current=True,tag='second',when=sec[3]); c2[sec[0]]+=1
        if p in (KDC.kinOf,KDC.residedAt): V.add((s,p,o))
        else: V.add((s,p,Literal(r['val'])))
    A.add((D[f'disagreement/{k}'],PROV.hadMember,a))
    fs=D['flatEntity/'+r['subj']] if k in SUBJ else D['flatEntity/record/'+item]
    fp=D[f'flatprop/{hashlib.md5(r["prop"].encode()).hexdigest()[:8]}']
    F.add((fp,RDFS.label,Literal(r['prop'])))
    if (fs,fp,None) not in F: F.add((fs,fp,Literal(r['val'])))
if NEWCHK and os.environ.get('KDC_WRITE_CHECKS'): json.dump(NEWCHK,open(SNAPCHK,'w',encoding='utf-8'),ensure_ascii=False,indent=1,sort_keys=True)
print('rq2 statements',len(rows),'groups',len(dis),'second checks',dict(c2),'snapshot mismatches',snapfail)
