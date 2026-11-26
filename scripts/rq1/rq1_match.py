"""RQ1 매칭 실험 — 기성(off-the-shelf) 문자열 방법이 한인 디아스포라 인명을 어떻게 쪼개고(split) 잘못 합치는지(merge) 측정.
입력: 통합검수 xlsx 인물표기 시트(Tier 1·2). 정답 = H열 동일인 ID(잠정; 사람확인 전)."""
import openpyxl,unicodedata,re,itertools,collections,json,sys
import hanja
from korean_romanizer.romanizer import Romanizer
from rapidfuzz.distance import JaroWinkler
from rapidfuzz import fuzz
import os
DATA=os.environ.get('KDC_DATA','mentions.json')
KJ=json.load(open(DATA))
M=[dict(row=m['row'],item=m['item'],form=m['form'],draft=m['form'],gold=m['gold'],script=m['script'],
        N={'supported':'확인','disputed':'미해결'}.get(m['identity']),agree=m['agree'],human=m['human']) for m in KJ['mentions']]
HON=r'\b(mr|mrs|miss|dr|doctor|president|colonel|rev|professor)\b\.?'
def k0(s): return s
def k1(s): return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
def k2(s):
    s=k1(s)
    s=s.replace('[sic]','')
    s=re.sub(r'--.*$','',s)                      # 표목 세목(--Archives)
    s=re.sub(r'\(?\d{4}\s*-\s*(\d{4})?\)?','',s) # 생몰년
    s=re.sub(r"['’]s\b",'',s)                    # 소유격
    s=re.sub(HON,'',s)
    s=re.sub(r"[.,'’\-\(\)\[\]·]",' ',s)
    toks=[t for t in s.split() if t]
    return ' '.join(sorted(toks))
def to_latin(s):
    s=unicodedata.normalize('NFKC',s)
    if re.search(r'[一-鿿]',s): s=hanja.translate(s,'substitution')
    out=[]
    for tok in re.split(r'(\s+|[()（）,·])',s):
        if re.search(r'[가-힣]',tok or ''):
            out.append(Romanizer(tok).romanize())
        else: out.append(tok or '')
    return ''.join(out)
def k4(s): return k2(to_latin(s))
class UF:
    def __init__(s,n): s.p=list(range(n))
    def f(s,x):
        while s.p[x]!=x: s.p[x]=s.p[s.p[x]]; x=s.p[x]
        return x
    def u(s,a,b): s.p[s.f(a)]=s.f(b)
def cluster_key(keyf,ms):
    d={};lab=[]
    for m in ms:
        k=keyf(m['form']); lab.append(d.setdefault(k,len(d)))
    return lab
def cluster_fuzzy(keyf,ms,th):
    keys=[keyf(m['form']) for m in ms];uf=UF(len(ms))
    for i,j in itertools.combinations(range(len(ms)),2):
        a,b=keys[i],keys[j]
        if not a or not b: continue
        if a==b or (min(len(a),len(b))>=4 and fuzz.token_sort_ratio(a,b)>=th): uf.u(i,j)
    return [uf.f(i) for i in range(len(ms))]
def evaluate(lab,ms):
    g=[m['gold'] for m in ms];n=len(ms)
    tp=fp=fn=0
    for i,j in itertools.combinations(range(n),2):
        sp=lab[i]==lab[j]; sg=g[i]==g[j]
        tp+=sp and sg; fp+=sp and not sg; fn+=sg and not sp
    P=tp/(tp+fp) if tp+fp else 1.0; R=tp/(tp+fn) if tp+fn else 1.0
    # B-cubed
    cl=collections.defaultdict(list);gl=collections.defaultdict(list)
    for i in range(n): cl[lab[i]].append(i); gl[g[i]].append(i)
    bp=sum(sum(1 for j in cl[lab[i]] if g[j]==g[i])/len(cl[lab[i]]) for i in range(n))/n
    br=sum(sum(1 for j in gl[g[i]] if lab[j]==lab[i])/len(gl[g[i]]) for i in range(n))/n
    split=sum(1 for k,v in gl.items() if len({lab[i] for i in v})>1)
    multi=sum(1 for k,v in gl.items() if len({m for m in (ms[i]['form'] for i in v)})>1)
    impure=[c for c,v in cl.items() if len({g[i] for i in v})>1]
    return dict(mentions=n,gold_entities=len(gl),pred_clusters=len(cl),
        extra_clusters=len(cl)-len(gl),split_entities=split,
        merged_clusters=len(impure),
        pairP=round(P,3),pairR=round(R,3),pairF1=round(2*P*R/(P+R),3) if P+R else 0,
        b3P=round(bp,3),b3R=round(br,3),b3F1=round(2*bp*br/(bp+br),3)), impure, cl
METHODS=[('M0 정확 일치',lambda ms:cluster_key(k0,ms)),
 ('M1 유니코드 NFKC+대소문자',lambda ms:cluster_key(k1,ms)),
 ('M2 M1+구두점·생몰년·경칭 제거·어순 무관',lambda ms:cluster_key(k2,ms)),
 ('M3 M2+퍼지(token_sort≥90)',lambda ms:cluster_fuzzy(k2,ms,90)),
 ('M4 M3+한자→한글→로마자 전사',lambda ms:cluster_fuzzy(k4,ms,90)),
 ('M5 M4 느슨한 퍼지(≥80)',lambda ms:cluster_fuzzy(k4,ms,80))]
SUBSETS={'전체(Tier1·2, 1인 표기)':lambda m:True,
 '두 검수 일치 행만':lambda m:m['agree']=='일치',
 '동일인 확인 행 + 선택 행(미해결 제외)':lambda m:m['N']!='미해결'}
if __name__=='__main__':
    res={}
    for sn,sf in SUBSETS.items():
        ms=[m for m in M if sf(m)]
        for mn,mf in METHODS:
            lab=mf(ms); e,imp,cl=evaluate(lab,ms); res[(sn,mn)]=(e,imp,cl,lab,ms)
            print(sn,'|',mn,e)
    json.dump({f'{a}||{b}':v[0] for (a,b),v in res.items()},open(os.environ.get('KDC_OUT','results.json'),'w'),ensure_ascii=False,indent=1)
