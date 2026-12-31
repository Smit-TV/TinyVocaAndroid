"""LANG...: finds the words of native.py for all front ends and a spelling of each that they read right -> res/LANG.json"""
import sys,os,json,collections,unicodedata,random,time,functools,multiprocessing
from concurrent.futures import ProcessPoolExecutor
from native import *
R=N/"res"; R.mkdir(parents=True,exist_ok=True)
MOST=int(os.environ.get("MOST","60000")); JOBS=int(os.environ.get("N","12"))
LATIN=set("fr de nl id it pl pt es sw tr vi ku uz da fi sr".split())
MARKS=dict(hi="\u094d",mr="\u094d",gu="\u0acd",bn="\u09cd",pa="\u0a4d",ur="\u064e\u064f\u0650\u0652",fa="\u064e\u064f\u0650\u0652",ar="\u064e\u064f\u0650\u0652\u0651")
MARKS["or"]="\u0b4d"
def base(x): return re.sub(r"\d+$","",x)
@functools.lru_cache(200000)
def sd(a,b):
    if a==b: return 0.
    if base(a)==base(b): return 1.
    p,q=ph.segs(base(a)),ph.segs(base(b))
    if not IPA or not p or not q: return 1.
    return max(.06,min(1.5,near(base(a),(base(b),))*1.3))
@functools.lru_cache(200000)
def gp(a):
    p=ph.segs(base(a)); return 1. if not IPA or not p else ph.gap(p[0],"",True)
IPA=True
def dist(y,t):
    if y==t: return 0.
    p=[0.]
    for b in t: p.append(p[-1]+gp(b))
    for a in y:
        q=[p[0]+gp(a)]
        for j,b in enumerate(t): q.append(min(p[j]+sd(a,b),p[j+1]+gp(a),q[j]+gp(b)))
        p=q
    return p[-1]
class G(F):
    """with the place of the stress"""
    def __init__(s,front,lang): F.__init__(s,front,lang); s.st={}
    def stress(s,w):
        r=s.st.get(w)
        if r is None:
            v=[]; mark=False
            for x,t in s.f(w) or []:
                if x=="ˈ": mark=True; continue
                if any(c in ph.V for c in ph.segs(x)): v.append(1 if t==1 or mark else 0); mark=False
            r=s.st[w]=tuple(v)
        return r
def norm(lang,y):
    """small differences of notation or speed that nobody corrects"""
    s=" ".join(y)
    for a,b in NORM.get(lang,()): s=re.sub(a,b,s)
    return tuple(s.split())
NORM=dict(de=[(r"ŋ ɡ(?= |$)","ŋ"),(r"ə (?=[nlm](?: |$))",""),(r"(?<=ɡ )ŋ$","n"),("ɛ ɐ","ɐ"),("ʁ|ɾ|r","ɐ")],es=[("β","b"),("ð","d"),("ɣ","ɡ"),("ŋ","n"),("ʎ|ʝ|j j","j"),("θ","s")],id=[("—","")])
def judge(w):
    if LANG not in LATIN and re.search("[a-z]",w): return w,{}
    out={}
    for k,(f,ms) in RES.items():
        v=verdict(LANG,ms,f,w)
        if v:
            y=f(w); t=v[0]
            if any("<" in x or x in ("—",",") for x in t+y): continue
            if norm(LANG,y)==norm(LANG,t): continue
            out[k]=v
    return w,out
def valid(c):
    if LANG=="ko": return all(0xac00<=ord(z)<=0xd7a3 for z in unicodedata.normalize("NFC",c))
    if unicodedata.category(c[0])[0]=="M": return False
    for a,b in zip(c,c[1:]):
        A,B=unicodedata.category(a),unicodedata.category(b)
        if B[0]=="M" and A[0]=="M" and not (LANG in("ur","fa","ar") or b in"ंঁঃંँੰ" or a in "ੱ়়"): return False
    return True
def fixone(x):
    w,v=x; fs=[(k,RES[k][0]) for k in RES]; tg={k:v[k][0] if k in v else f(w) for k,f in fs}
    st={k:f.stress(w) for k,f in fs} if not next(iter(RES.values()))[0].tone else {}
    nf=LANG=="ko"
    def cost(c,lim=9e9):
        x=unicodedata.normalize("NFC",c) if nf else c; t=0; r=[]
        for k,f in fs:
            e=dist(f(x),tg[k])
            if st and e<.5 and len(f.stress(x))==len(st[k]) and f.stress(x)!=st[k]: e+=.4
            t+=e; r.append(e)
            if t>=lim: return t,r
        return t,r
    cur=unicodedata.normalize("NFD",w) if nf else w; b0,r0=cost(cur); beam=[(b0,cur)]; seen={cur}; best=(b0,cur,r0)
    for step in range(3):
        cand={}
        for b,cur in beam:
            for i in range(len(cur)+1):
                for x in ALPHA: cand.setdefault(cur[:i]+x+cur[i:],b)
                if i<len(cur):
                    cand.setdefault(cur[:i]+cur[i+1:],b)
                    for x in ALPHA: cand.setdefault(cur[:i]+x+cur[i+1:],b)
        nxt=[]
        for c,b in cand.items():
            if c in seen or len(c)<1 or not valid(c): continue
            seen.add(c); t,r=cost(c,b)
            if t<b-.04: nxt.append((t+.01*(step+1),c,r))
        if not nxt: break
        nxt.sort(key=lambda z:(z[0],abs(len(z[1])-len(w)))); beam=[z[:2] for z in nxt[:2]]
        if nxt[0][0]<best[0]: best=nxt[0]
        if best[0]<.05*len(fs): break
        if time.time()-T0>LIMIT: break
    x=unicodedata.normalize("NFC",best[1]) if nf else best[1]
    return w,x,{k:("".join(f(w)),"".join(tg[k]),v[k][1] if k in v else 0,round(a,2),round(b,2),"".join(f(x))) for (k,f),a,b in zip(fs,r0,best[2])}
def fit(k):
    f,_=RES[k]; out=[]
    for d in SOURCES:
        w=[x for x in WL if x in d]; m=Model(); m.fit([(d[x],f(x)) for x in w[:6000] if f(x)]); m.al=m.al[:1]; out.append(m)
    return [(dict(m.c),m.n,dict(m.ctx),m.tot,m.al) for m in out],f.memo
def study2(lang):
    global RES,SOURCES,WL
    SOURCES,WL,fr=data(lang,MOST); RES={}
    for k,(l,ps) in fe.fronts().items():
        here=[p for p in ps if (fe.V/p).exists()]
        if l==lang and here: RES[k]=(G(fe.Front(k,here[0]),lang),[])
    with ProcessPoolExecutor(min(len(RES),8),mp_context=multiprocessing.get_context("fork")) as ex:
        for k,(ms,memo) in zip(RES,ex.map(fit,RES)):
            f=RES[k][0]; f.memo.update(memo)
            for (c,n,ctx,tot,al),d in zip(ms,SOURCES):
                m=Model(); m.c=collections.defaultdict(collections.Counter,c); m.n=n; m.ctx=collections.defaultdict(collections.Counter,ctx); m.tot=tot; m.al=al; RES[k][1].append((m,d))
    return RES,WL,fr
def main(lang):
    global RES,LANG,ALPHA,IPA,T0,LIMIT
    import native; native.F=G; T0=time.time(); LIMIT=float(os.environ.get("BUDGET","900")); LANG=lang
    RES,L,fr=study2(lang); print(lang,list(RES),"words",len(L),f"{time.time()-T0:.0f}s",flush=True)
    one=set()
    for f,_ in RES.values():
        for s in f.f.sym or []: one.add(s)
    IPA=sum(not ph.segs(s) for s in one)<len(one)*.5 and "ch" not in one
    cnt=collections.Counter(c for w in L[:20000] for c in (unicodedata.normalize("NFD",w) if lang=="ko" else w))
    n=sum(cnt.values()); ALPHA=[c for c,k in cnt.most_common(50) if k>n/3000]; ALPHA+=[c for c in MARKS.get(lang,"") if c not in ALPHA]
    if lang=='fa': ALPHA=list('اوی\u064e\u064f\u0650\u0652')
    cx=multiprocessing.get_context("fork")
    if JOBS==1: bad=[x for x in map(judge,L) if x[1]]
    else:
        with ProcessPoolExecutor(JOBS,mp_context=cx) as ex: bad=[x for x in ex.map(judge,L,chunksize=100) if x[1]]
    en=words.freq("en") if lang in LATIN else {}
    def keep(x):
        w,v=x; two=max(y[1] for y in v.values())
        if lang in ('de','es') and two<2: return False
        if len(w)<(4 if lang in LATIN|{"bg","be","kk","sr","el"} else 3) and two<2: return False
        if lang in LATIN and two<2 and en.get(w,0)>fr.get(w,0)+.3: return False
        if lang in LATIN|{"bg","be","kk","sr"} and not re.search("[aeiouyàâäáãåæéèêëíìîïóòôöõøúùûüıýąęěаеиоуыэюяёіўәөүұъ]",w): return False
        return True
    bad=[x for x in bad if keep(x)]; print(lang,"wrong",len(bad),f"{time.time()-T0:.0f}s",flush=True)
    T0=T0+0; LIMIT+=time.time()-T0
    if JOBS==1: res=list(map(fixone,bad))
    else:
        with ProcessPoolExecutor(JOBS,mp_context=cx) as ex: res=list(ex.map(fixone,bad,chunksize=2))
    good=[]
    for w,x,d in res:
        im=[k for k,v in d.items() if v[2] and v[4]<=.16]; harm=[k for k,v in d.items() if v[4]>v[3]+.1 and not (v[2]==0 and v[4]<=.16)]
        if x!=w and im and not harm: good.append((w,x,d))
    (R/f"{lang}.json").write_text(json.dumps(good,ensure_ascii=False)); r=random.Random(4)
    print(lang,"fixed",len(good),"two",sum(max(v[2] for v in d.values())>1 for *_,d in good),f"{time.time()-T0:.0f}s\n"," ".join(f"{w}={x}"+"".join(f"[{v[0]}>{v[1]}]{v[2]}" for v in list(z for z in d.values() if z[2])[:1]) for w,x,d in r.sample(good,min(45,len(good)))),flush=True)
if __name__=="__main__":
    for l in sys.argv[1:]: main(l)
