import json,sys,os,re,unicodedata,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import ev
S=ev.S
os.environ['KDC_DATA']=S+'data/mentions.json'; sys.path.insert(0,S+'scripts/rq1')
from rq1_code import codes,multi,ent
N=lambda s:unicodedata.normalize('NFKC',s); W=lambda s:re.sub(r'\s+',' ',s).strip()
REF={}
for e,c in ent.items(): REF[e]=max(c.items(),key=lambda x:(x[1],))[0]
def full(path):
    ex={json.loads(l)['item_id']:json.loads(l) for l in open(path,encoding='utf-8')}
    txt={k:open(ev.SNAPDIR+k+'.txt',encoding='utf-8').read() for k in ex if os.path.exists(ev.SNAPDIR+k+'.txt')}
    R=collections.OrderedDict()
    # 1 quotes
    q=collections.Counter(); vals=[0,0]; dl=[0,0]; ids=[0,0]; total=collections.Counter()
    for k,d in ex.items():
        if d.get('status')!='ok' or k not in txt: continue
        T=txt[k]
        for kind,L in d['result'].items():
            total[kind]+=len(L)
            for e in L:
                s=e.get('quote') or ''
                Tw=W(T); sw=W(s)
                if sw in Tw: q['exact']+=1
                elif unicodedata.normalize('NFC',sw) in unicodedata.normalize('NFC',Tw): q['nfc']+=1
                elif re.sub(r'\s','',unicodedata.normalize('NFC',s)) in re.sub(r'\s','',unicodedata.normalize('NFC',T)): q['space']+=1
                elif re.sub(r'\[\d+\]|\d+|[\u00b9\u00b2\u00b3\u2070-\u2079]|\s','',unicodedata.normalize('NFC',s)) in re.sub(r'\[\d+\]|\d+|[\u00b9\u00b2\u00b3\u2070-\u2079]|\s','',unicodedata.normalize('NFC',T)): q['foot']+=1
                else: q['none']+=1
                vk={'person_names':'name_as_written','dates':'date_as_written','places':'place_as_written'}.get(kind)
                if vk: vals[1]+=1; vals[0]+= W(e.get(vk) or '') in W(T)
                if kind=='dates': dl[1]+=1; dl[0]+=bool((e.get('event_or_field_label') or '').strip())
                if kind=='identity_statements': ids[1]+=1; ids[0]+= W(s) in W(T)
    R['entries']=sum(total.values()); R['quotes exact/nfc/space/foot/none']=(q['exact'],q['nfc'],q['space'],q['foot'],q['none'])
    R['values verbatim %']=round(100*vals[0]/vals[1],1); R['dates labelled']=(dl[0],dl[1],round(100*dl[0]/dl[1],1)); R['identity returned/quoted exact']=(ids[1],ids[0])
    o,pres,per=ev.evaluate(path)
    R['processed/present']=(o['processed'],pres); R['exact/longer/unified/not']=(o['1'],o['2'],o['3'],o['4']); R['intact share']=round((o['1']+o['2'])/pres,3)
    # CP attestations
    cp=collections.Counter()
    for a in ev.att:
        if a['row'] in per and not per[a['row']].startswith('5') and N(a['form'])!=a['form']: cp[per[a['row']][0]]+=1
    R['CP kept/unified/not']=(cp['1']+cp['2'],cp['3'],cp['4'])
    # joint entries
    jk=js=jn=0
    for a in ev.att:
        if not a['pair']: continue
        d=ex.get(a['item'])
        if not d or d.get('status')!='ok': continue
        names=[W(e.get('name_as_written') or '') for e in d['result']['person_names']]
        f=W(a['form']); first=f.split(' and ')[0].replace('Dr. ','').split()[0]
        if any(f in n for n in names): jk+=1
        elif any(first in n for n in names): js+=1
        else: jn+=1
    R['joint kept/split/none']=(jk,js,jn)
    # omission by variant type, items where the model returned some names
    empty={k for k,d in ex.items() if d.get('status')=='ok' and not any(d['result'].values())}
    pn=[0,0]; rf=[0,0]
    for m in ev.att:
        if m['pair'] or m['row'] not in per or per[m['row']].startswith('5') or m['item'] in empty: continue
        om=per[m['row']].startswith('4')
        if m['gold'] in multi and 'PN' in codes(m['gold'],m['form']): pn[1]+=1; pn[0]+=om
        isref=(m['gold'] not in multi) or not codes(m['gold'],m['form'])
        if isref: rf[1]+=1; rf[0]+=om
    R['omitted: pen names']=tuple(pn); R['omitted: reference/only forms']=tuple(rf); R['items with no names']=sorted(empty)
    return R
if __name__=='__main__':
    res={p.split('/')[-2]:full(p) for p in sys.argv[1:]}
    keys=list(next(iter(res.values())).keys())
    for k in keys: print(f'{k:34}',' | '.join(str(res[r][k]) for r in res))
