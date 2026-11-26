import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..'))
SNAPDIR=_os.environ.get('KDC_SNAPSHOTS',_os.path.join(ROOT,'snapshots'))+_os.sep
import json,sys,unicodedata,collections,re
S=ROOT+_os.sep
J=json.load(open(S+'data/mentions.json',encoding='utf-8'))
PAIRS=[(392,'C09','Chan Ho and Mollie Hong Min'),(458,'C13','Doug and Caroline Yee'),(461,'C13','George and Nancy Ellis'),(463,'C13','Dr. Peter and Leila Diamond'),(465,'C13','Warren and Carolyn Luke'),(470,'C13','Joe and Elena Chan')]
att=[dict(row=m['row'],item=m['item'],form=m['form'],gold=m['gold'],pair=False) for m in J['mentions']]+[dict(row=r,item=i,form=f,gold=None,pair=True) for r,i,f in PAIRS]
N=lambda s:unicodedata.normalize('NFKC',s)
def evaluate(path):
    ex={}
    for l in open(path,encoding='utf-8'):
        d=json.loads(l); ex[d['item_id']]=d
    txt={k:open(SNAPDIR+k+'.txt',encoding='utf-8').read() for k in ex if __import__('os').path.exists(SNAPDIR+k+'.txt')}
    out=collections.Counter(); per={}
    for a in att:
        d=ex.get(a['item'])
        if a['pair'] or not d or a['item'] not in txt or d.get('status')!='ok': continue
        out['processed']+=1
        T=re.sub(r'\s+',' ',txt[a['item']]); f=a['form']
        if f not in T: per[a['row']]='5 form not in text'; out['5']+=1; continue
        names=[re.sub(r'\s+',' ',e.get('name_as_written') or '') for e in d['result']['person_names']]
        if f in names: o='1 exact'
        elif any(f in n for n in names): o='2 inside longer'
        elif any(N(f)==N(n) or N(f) in N(n) for n in names): o='3 unified only'
        else: o='4 not returned'
        per[a['row']]=o; out[o[0]]+=1
    pres=out['processed']-out['5']
    return out,pres,per
if __name__=='__main__':
    for p in sys.argv[1:]:
        o,pres,_=evaluate(p); print(p.split('/')[-2],'processed',o['processed'],'present',pres,'exact',o['1'],'longer',o['2'],'unified',o['3'],'not',o['4'],'kept intact',o['1']+o['2'],round((o['1']+o['2'])/pres,3))
