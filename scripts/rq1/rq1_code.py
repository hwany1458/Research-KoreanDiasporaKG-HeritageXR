"""RQ1 실패 유형 초벌 코딩(Claude) — 규칙 + 수기 사전. 사람 검토 필요."""
from rq1_match import *
import openpyxl
CODES={'CP':'코드포인트 차이(호환 한자)','SC':'문자체계 차이(한글·한자·라틴·외국명 한글 전사)','RO':'로마자 표기 변이',
'HV':'한자 자형·이형 차이','FM':'형식 차이(어순·구두점·띄어쓰기·대소문자·생몰년·표목 세목)','HO':'경칭·직함 부가',
'IN':'중간 이니셜 축약·생략','PA':'부분 이름(성만·이름만)','EN':'영어 이름 ↔ 한국 이름','MA':'혼인에 따른 성 변경',
'FA':'가족 재편(모친 재혼 등)에 따른 성 변경','PN':'호·자·별칭·이명(본명 외 이름)','TY':'원문 오기'}
MAN={ # 수기 코드(규칙으로 판단할 수 없는 사실 기반 코드). 근거: 동일인 시트·원문 인용
'P001':{'Ahn':'PA','島山':'PN','도산':'PN','도산(島山)':'PN SC','도산 안창호':'PN','도산안창호':'PN','도산 안창회':'PN TY',
        'Dosan Ahn Chang Ho':'PN','Dosan Ahn Chang-ho':'PN','Dosan Chang Ho Ahn':'PN FM',"An, Ch'ang-ho, 1878-1938":'RO FM',
        "An, Ch'ang-ho,--1878-1938":'RO FM','An, Chang-ho, 1878-1938':'RO FM','Ahn Changho':'RO','安昌浩':'HV'},
'P002':{'Helen Ahn':'EN MA','Helen':'EN PA','Mrs. Ahn':'MA HO PA','Helen Lee Ahn':'EN MA','헬렌 안':'EN MA','헬렌 안(Helen Ahn)':'EN MA',
        '이헬렌':'EN','안혜련':'MA','혜련':'PA','Lee Hye-Ryeon':'RO','Hea Ryun Lee':'RO','Hye Ryeon Lee':'RO'},
'P003':{'Philip':'EN PA','Phillip Ahn':'EN TY','Philip Ahn':'EN','Ahn, Philip, 1905-1978':'EN FM','Ahn, Philip,--1905-1978':'EN FM','필립':'EN PA','안필립':'EN'},
'P004':{'Philson':'EN PA','Philson Ahn':'EN'},
'P005':{'Susan Ahn Cuddy':'EN MA','Cuddy, Susan Ahn, 1915-2015':'EN MA FM','Cuddy, Susan Ahn, 1915-':'EN MA FM','Cuddy':'MA PA','Susan':'EN PA'},
'P006':{'Soorah':'EN PA','Soorah Ahn Buffum':'EN MA'},
'P007':{'Ralph':'EN PA','Ralph Ahn':'EN','랄프 안':'EN','안필영':'EN'},
'P101':{'경보':'PN','景輔':'PN','계원':'PN','桂園':'PN','노진방':'PN','盧鎭邦':'PN'},
'P102':{'쌀의 대왕':'PN','백미대왕':'PN','Chong-lim kim':'RO FM','金種林':'HV'},
'P104':{'吳臨河':'HV'},
'P109':{'격암':'PN','格巖':'PN'},
'P201':{'雩南李承晩':'PN','Rhee':'PA','Synghman [sic] Rhee':'TY','Rhee Syngman':'FM','Doctor Rhee':'HO PA','Dr. Rhee':'HO PA',
        'president Syngman Rhee':'HO FM','Rhee, Syngman, 1875-1965':'FM'},
'P301':{'Susan Chun':'MA','Susan Chun Lee':'MA','Susan Lee':'MA','Mrs. Henry D.B.Lee':'MA HO FM','Susan':'PA'},
'P302':{'Henry Lee':'IN','Mr. Henry D. Lee':'HO IN','Henry D. Lee':'IN','Henry D.B. Lee':'IN'},
'P307':{'Mollie Hon Min':'TY','Min, Mollie':'FM IN'},
'P311':{'Chang, Roberta':'FM IN'},
'P313':{'Ham':'PA','Ham, Ho Young, 1868-1954--Archives.':'FM'},
'P316':{'An':'PA'},'P317':{'Itō':'PA'},
'P320':{'Timothy Y.C. Choy':'IN'},'P321':{'Samuel':'PA','Samuel W.Y. Lee':'IN'},'P322':{'Dorothy':'PA','Dorothy A. Lee':'IN'},
'P323':{'Rose Lee':'IN'},'P324':{'Ellen Lee':'FA IN','Ellen O.I. Craig Choy':'MA','Ellen O.I. Lee':'FA'},
'P325':{'Stella':'EN PA','Stella O.H. Lee':'FA EN','Ok Hei Lyu':'FA EN'},
'P304':{'Timothy Wee':'IN','Wee, Timothy':'FM IN','Timothy I Wee':'FM'},
'P326':{'Colonel James Terry Craig':'HO'},
}
def script(s):
    h=bool(re.search(r'[가-힣]',s)); c=bool(re.search(r'[一-鿿豈-﫿]',s)); l=bool(re.search(r'[A-Za-z]',s))
    return '+'.join(x for x,y in (('한글',h),('한자',c),('라틴',l)) if y)
dn={k:(v['ko'],v['en']) for k,v in KJ['persons'].items()}
ent=collections.defaultdict(collections.Counter)
for m in M: ent[m['gold']][m['form']]+=1
multi={k for k,v in ent.items() if len(v)>1}
def codes(e,f):
    cs=set((MAN.get(e,{}).get(f,'') or '').split())
    if unicodedata.normalize('NFKC',f)!=f: cs.add('CP')
    scs={script(x) for x in ent[e]}
    if len(scs)>1 and script(f)!='라틴': cs.add('SC')
    if re.search(HON,f.casefold()): cs.add('HO')
    if re.search(r'\d{4}|--',f) or re.match(r'^[^,]+, ',f): cs.add('FM')
    lat=[x for x in ent[e] if script(x)=='라틴']
    if script(f)=='라틴' and len(lat)>1 and not cs & {'FM','HO','IN','PA','EN','MA','FA','PN','TY','RO'}:
        # 라틴 형태 간 차이가 형식뿐인지
        if any(k2(f)==k2(x) and f!=x for x in lat): cs.add('FM')
    return sorted(cs)
if __name__=='__main__':
    rows=[]
    for e in sorted(multi):
        for f,c in ent[e].items():
            rows.append((e,dn.get(e,(None,None))[0],dn.get(e,(None,None))[1],f,c,script(f),' '.join(codes(e,f))))
    for r in rows: print(r)
