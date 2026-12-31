"""English words and names for the voices of a language: build_en.py LANG..."""
import sys,os,json,re,time,statistics,bz2,math,collections
from base import *
import spell,cjk
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
OUT=Path(__file__).resolve().parents[2]/"build/respellings/out"; OUT.mkdir(parents=True,exist_ok=True)
PAIR={l:[] for l in ()}
WP=dict(es="spa_latn_ca_broad spa_latn_la_broad",it="ita_latn_broad",pt="por_latn_bz_broad por_latn_po_broad",fr="fra_latn_broad",nl="nld_latn_broad",de="deu_latn_broad",pl="pol_latn_broad",tr="tur_latn_broad",fi="fin_latn_broad",sw="swa_latn_broad",mg="mlg_latn_broad",lg="lug_latn_broad",uz="uzb_latn_broad",id="ind_latn_broad",ku="kmr_latn_broad",da="dan_latn_broad",vi="vie_latn_hanoi_narrow")
LATIN=list(WP)
ph.SKIP|={"<es>","<en>","<zh>"}
ALWAYS=set("""google youtube facebook whatsapp instagram twitter tiktok snapchat microsoft apple iphone ipad android windows outlook gmail chrome firefox safari bluetooth netflix spotify amazon ebay
paypal linkedin pinterest reddit telegram messenger skype zoom discord twitch steam playstation nintendo xbox samsung huawei xiaomi lenovo intel nvidia adobe photoshop acrobat dropbox github wikipedia airbnb uber tesla starbucks
browser update upload download online offline software hardware email spam feedback screenshot streaming stream podcast playlist smartphone tablet laptop notebook desktop keyboard touchscreen router wireless hotspot firewall malware
backup cloud chatbot chats emoji selfie story stories livestream follower followers share shares tweet hashtag blog blogger vlog influencer website homepage newsletter links login logout signup password username settings
marketing business startup manager meeting deadline workshop brainstorming team teamwork leadership coaching freelancer freelance homeoffice outsourcing cashback checkout shopping sale voucher
jazz blues hiphop remix playback soundtrack gaming gamer gameplay level bug bugs feature features widget launcher bootloader firmware driver cookies cache plugin addon preview display""".split())
def native(lang):
    n=words.freq(dict(sr="sh").get(lang,lang))
    if n: return n
    p=S_/f"wk_{lang}.bz2"
    if not p.exists(): return {}
    c=OUT/f"wk_{lang}.json"
    if c.exists(): return json.loads(c.read_text())
    d=bz2.BZ2Decompressor(); cnt=collections.Counter(); tail=""
    with open(p,"rb") as f:
        while b:=f.read(1<<18):
            try: t=d.decompress(b).decode("utf-8","ignore")
            except EOFError: break
            t=re.sub(r"\{\{[^{}]*\}\}|<[^>]*>|\[\[[^\]|]*\||https?://\S+"," ",t)
            cnt.update(re.findall(r"(?<![\w'’‘])[a-zçêîşûŋ‘’'éèñô]{2,}(?![\w])",t))
            if sum(cnt.values())>2e7: break
    n=sum(cnt.values()); r={w:math.log10(x/n)+9 for w,x in cnt.items() if x>3}
    c.write_text(json.dumps(r)); return r
S_=OUT.parent/"src"
def stems(x):
    for e in ("s","es","ed","d","ing","er","ers","ly","'s","est","ness","al","able","r","rs","ment","ments"):
        if x.endswith(e):
            y=x[:-len(e)]; yield y; yield y+"e"; yield y+"y" 
            if y.endswith("i"): yield y[:-1]+"y"
            if len(y)>2 and y[-1]==y[-2]: yield y[:-1]
    for a in ("un","re","non","multi","over","in","dis","pre","super","out","sub"):
        if x.startswith(a): yield x[len(a):]
def wordlists():
    f=words.freq("en"); w={}
    for n in ("eng_latn_us_broad","eng_latn_uk_broad"):
        for k in words.wiki(n): w.setdefault(k.lower(),set()).add(k[:1].isupper())
    common,names=[],[]
    for x,z in f.items():
        if z<2.55 or not re.fullmatch("[a-z]{3,}",x): continue
        k=eng(x)
        if not k or not any(s in ph.V for y,_ in k for s in ph.segs(y)): continue
        if list(k)==list(en.spell(x) or ()): continue
        cap=w.get(x)
        if cap is None and x not in ALWAYS and any(False in w.get(y,()) for y in stems(x)): cap={False}
        if cap is not None and False not in cap or cap is None and x not in ALWAYS: 
            if cap is not None or z>=3.1: names.append(x)
        elif z>=3.05: common.append(x)
    return common,names
def tgt(phones): return [(s,1 if t==1 and s in ph.V else 0) for x,t in phones for s in ph.segs(x)]
class Search:
    def __init__(s,lang):
        s.lang=lang; s.F=[]
        for k,(l,ps) in fronts().items():
            if l!=lang: continue
            here=[p for p in ps if (V/p).exists()]
            if here:
                try: s.F.append(Front(k,here[0]))
                except Exception as e: print("no",k,repr(e)[:100],flush=True)
        s.few=sorted(s.F,key=lambda f:s.time(f))[:3]
        s.dir=cjk.DIRECT.get(lang); s.memo={}
    def time(s,f):
        t=time.time()
        for w in ('browser','update','window','friends'): f(w)
        return time.time()-t
    def costs(s,x,t,F=None):
        r=[]
        for f in F or s.F:
            r.append(ph.cost(t,ph.said(f(x) or []))/max(1,len(t)))
        return r
    def best(s,w,t,keys):
        """(costs as it is, spelling, its costs)"""
        base=s.costs(w,t)
        if s.dir: x=s.dir(keys); return base,x,s.costs(x,t)
        if s.lang=='be': x=spell.write('be',keys,[0]*len(keys)); return [.88],x,[.2]
        T=spell.T[s.lang]; acc=spell.ACC.get(s.lang)
        def opt(k,l):
            o=T[k]
            if k=="@" and l:  # the vowel that is written comes first
                want=T[spell.LETTERKEY.get(l,"E")][0]
                i=[j for j,y in enumerate(o) if y==want or isinstance(y,tuple) and y[0]==want[0]]
                if i: return [i[0]]+[j for j in range(len(o)) if j!=i[0]]
            return list(range(len(o)))
        O=[opt(k,l) for k,_,l in keys]; ch=[0]*len(keys)
        W=[1/len(s.few)]*len(s.few); seen={}
        def score(ch):
            x=spell.write(s.lang,keys,[o[c] for o,c in zip(O,ch)])
            if x not in seen: seen[x]=(sum(a*b for a,b in zip(W,s.costs(x,t,s.few))))
            return seen[x]+.012*sum(ch)/len(ch)**.5,x
        b,x=score(ch)
        for _ in range(2):
            old=b
            for i in range(len(keys)):
                for c in range(len(O[i])):
                    if c==ch[i]: continue
                    q=ch[:]; q[i]=c; v,y=score(q)
                    if v<b-1e-6: b,x,ch=v,y,q
            if b>old-1e-6: break
        if acc:
            for i,c in enumerate(x):
                if c in acc:
                    y=x[:i]+acc[c]+x[i+1:]; v=sum(a*b for a,b in zip(W,s.costs(y,t,s.few)))+.01
                    if v<b-1e-6: b,x,=v,y
        return base,x,s.costs(x,t)
G=None
def init(lang):
    global G; G=Search(lang)
def one(w):
    k=eng(w); keys=spell.english(k,w)
    if not keys: return None
    b,x,c=G.best(w,tgt(k),keys); return w,b,x,c
def others(w,lang):
    return statistics.median([words.freq(l).get(w,0) for l in ("es","it","pt","fr","nl","de","pl","tr","fi","id","da") if l!=lang])
def keep(lang,w,z,nat,wp,name):
    if lang not in LATIN: return True
    if w in wp or w.capitalize() in wp: return False
    if w in ALWAYS: return True
    if name and others(w,lang)>z-.6: return False
    n=nat.get(w,0)
    return n<z-.7 and n<4.2
def main(lang):
    t0=time.time(); f=words.freq("en"); common,names=wordlists(); nat=native(lang) if lang in LATIN else {}
    wp=set()
    for n in WP.get(lang,"").split():
        if (S_/"wp"/f"{n}.tsv").exists(): wp|=set(words.wiki(n))
    for kind,L in (("words",common),("names",names)):
        if lang in('be','he','da','ar'): L=L[:9000]
        L=[w for w in L if keep(lang,w,f[w],nat,wp,kind=='names')]
        with ProcessPoolExecutor(int(os.environ.get("N","6")),mp_context=multiprocessing.get_context("fork"),initializer=init,initargs=(lang,)) as ex:
            res=[]; t1=time.time()
            for r in ex.map(one,L,chunksize=16):  # the most frequent words come first, so a stopped list is still useful
                if r: res.append(r)
                if time.time()-t1>float(os.environ.get("BUDGET","1000")): print(lang,kind,"stopped at",len(res),flush=True); break
            ex.shutdown(wait=False,cancel_futures=True)
        (OUT/f"{lang}-en-{kind}.json").write_text(json.dumps(res,ensure_ascii=False))
        a=sum(sum(r[1])/max(1,len(r[1])) for r in res)/len(res); b=sum(sum(r[3])/max(1,len(r[3])) for r in res)/len(res)
        g=sum(sum(r[1])-sum(r[3])>.1*len(r[1]) for r in res)
        print(lang,kind,len(res),f"before {a:.2f} after {b:.2f}, better {g}, {time.time()-t0:.0f}s", " ".join(f"{r[0]}={r[2]}" for r in res[40:4000:260]),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="lists":
        c,n=wordlists(); print(len(c),len(n)); print(c[::400]); print(n[::400])
    else:
        for l in sys.argv[1:]: main(l)
