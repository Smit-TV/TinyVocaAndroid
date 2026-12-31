"""Words of a language that its front ends say otherwise than a pronunciation dictionary does.
How the dictionary's notation is written in a front end's symbols is learnt from the words themselves: which symbol stands for which sound between
which neighbours. Where a word departs from a rule that nearly all the others keep, the dictionary is believed and the symbols it would give are the target."""
import sys,os,json,re,collections,math,unicodedata,random,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import fe,ph,words
N=Path(__file__).resolve().parents[2]/"build/respellings/native"; SRC=N/"src"
TONE={"zh","th","vi"}
def ipa(s):
    """a string of IPA -> phones"""
    out=[]; tie=False
    for ch in unicodedata.normalize("NFD",s.replace("g","ɡ")):
        if ch in ".ˈˌ'|‿ -()/": continue
        if ch in "˥˦˧˨˩": 
            if out: out[-1]+=ch
            continue
        c=unicodedata.category(ch)
        if ch=="͡": tie=True; out[-1]+=ch; continue
        if tie: out[-1]+=ch; tie=False; continue
        if out and (c[0]=="M" or c=="Lm" and ch!="ʔ" or ch in "ːˑʰʲʷ͈"): out[-1]+=ch
        elif c[0] in "LS": out.append(ch)
    return tuple(out)
def tsv(p,split):
    d={}
    for l in open(p,encoding="utf-8"):
        a=l.rstrip("\n").split("\t")
        if len(a)<2: continue
        for r in split(a): 
            if r: d.setdefault(unicodedata.normalize("NFC",a[0].strip()),set()).add(r)
    return d
def mfa(n): return tsv(SRC/"mfa"/f"{n}.dict",lambda a:[tuple(x for x in a[-1].split() if x not in("spn","sil"))])
def ipad(n): return tsv(SRC/"ipa"/f"{n}.txt",lambda a:[ipa(x) for x in a[1].split(",")])
def goog(n): return tsv(SRC/"goog"/f"{n}.tsv",lambda a:[tuple(x for x in a[1].split() if x!=".")])
def wk(*n):
    d={}
    for x in n:
        for w,ps in words.wiki(x).items(): d.setdefault(unicodedata.normalize("NFC",w),set()).update(tuple(p) for p in ps)
    return d
S=dict(ar=[("mfa","arabic_mfa"),("wk","ara_arab_broad")],bg=[("mfa","bulgarian_mfa"),("wk","bul_cyrl_narrow")],fr=[("mfa","french_mfa"),("wk","fra_latn_broad"),("ipad","fr_FR")],de=[("mfa","german_mfa"),("wk","deu_latn_broad")],
  nl=[("wk","nld_latn_broad"),("ipad","nl")],el=[("wk","ell_grek_broad"),("mfa","greek_cv")],hi=[("wk","hin_deva_broad"),("mfa","hindi_cv")],id=[("wk","ind_latn_broad"),("mfa","indonesian_cv")],it=[("wk","ita_latn_broad"),("mfa","italian_cv")],
  ko=[("mfa","korean_mfa"),("wk","kor_hang_narrow"),("ipad","ko")],pl=[("mfa","polish_mfa"),("wk","pol_latn_broad")],pt=[("mfa","portuguese_brazil_mfa"),("wk","por_latn_bz_broad")],sr=[("mfa","serbocroatian_mfa"),("wk","hbs_cyrl_broad")],
  es=[("mfa","spanish_latin_america_mfa"),("wk","spa_latn_la_broad")],sw=[("mfa","swahili_mfa"),("ipad","sw")],ta=[("mfa","tamil_mfa"),("wk","tam_taml_broad")],th=[("mfa","thai_mfa"),("wk","tha_thai_broad")],tr=[("mfa","turkish_mfa"),("wk","tur_latn_broad")],
  ur=[("wk","urd_arab_broad"),("mfa","urdu_cv")],vi=[("wk","vie_latn_hanoi_narrow"),("mfa","vietnamese_hanoi_mfa")],kk=[("wk","kaz_cyrl_broad","kaz_cyrl_narrow"),("mfa","kazakh_cv")],ku=[("wk","kmr_latn_broad"),("mfa","kurmanji_cv")],
  pa=[("wk","pan_guru_broad"),("mfa","punjabi_cv")],bn=[("goog","bn"),("wk","ben_beng_rarh_broad")],si=[("goog","si"),("wk","sin_sinh_broad")],fa=[("wk","fas_arab_broad"),("ipad","fa")],he=[("wk","heb_hebr_broad")],
  mr=[("wk","mar_deva_broad")],te=[("wk","tel_telu_broad")],kn=[("wk","kan_knda_broad")],ml=[("wk","mal_mlym_broad")],gu=[("wk","guj_gujr_broad")],da=[("wk","dan_latn_broad")],fi=[("wk","fin_latn_broad"),("ipad","fi")],
  ckb=[("wk","ckb_arab_broad")],be=[("wk","bel_cyrl_narrow")],sa=[("wk","san_deva_broad")],uz=[("mfa","uzbek_cv")])
S["or"]=[("ipad","or")]
def load(lang): return [globals()[k](*n) for k,*n in S[lang]]
def low(lang,w): return w.replace("I","ı").replace("İ","i").lower() if lang=="tr" else w.lower()
def ok(w): return len(w)>1 and all(unicodedata.category(c)[0] in "LM" or c=="\u200c" for c in w)
class F:
    def __init__(s,front,lang): s.f=front; s.tone=lang in TONE; s.memo={}
    def __call__(s,w):
        r=s.memo.get(w)
        if r is None:
            r=[]
            for x,t in s.f(w) or []:
                if x in ph.SKIP or x in ("ˈ","ˌ","<sp>"," ","<es>","。",".") : continue
                r.append(x+str(t) if s.tone else x)
            s.memo[w]=r=tuple(r)
            if len(s.memo)>400000: s.memo.clear()
        return r
GL={frozenset(x):v for x,v in ((("ɥ","y"),.1),(("ɥ","ʏ"),.15),(("w","u"),.1),(("w","ʊ"),.15),(("w","o"),.25),(("j","i"),.1),(("j","ɪ"),.15),(("j","e"),.3),(("ɥ","w"),.3),(("ɥ","ø"),.3),(("ɹ","ə"),.6),(("ɐ","ʁ"),.3),(("ɐ","r"),.4),(("ɐ","ɾ"),.4))}
def dd(p,q): return GL.get(frozenset((p,q))) if frozenset((p,q)) in GL else ph.d(p,q)
def near(a,chunk):
    x=ph.segs(re.sub("[˥˦˧˨˩]","",a)); y=tuple(z for c in chunk for z in ph.segs(re.sub(r"\d+$","",c)))
    if not y: return .9
    n=max(len(x),len(y),1); return (sum(dd(p,q) for p,q in zip(x,y))+.7*abs(len(x)-len(y)))/n+.12*(len(chunk)-1)
class Model:
    def __init__(s): s.c=collections.defaultdict(collections.Counter); s.n=collections.Counter(); s.pm={}
    def cost(s,a,ch):
        p=s.pm.get((a,ch))
        if p is None: p=s.pm[a,ch]=math.exp(-4*near(a,ch))
        return -math.log((s.c[a][ch]+3*p+1e-4)/(s.n[a]+3))
    def align(s,src,y):
        n,m=len(src),len(y); INF=1e9; D=[[INF]*(m+1) for _ in range(n+1)]; B=[[0]*(m+1) for _ in range(n+1)]; D[0][0]=0
        for i in range(n):
            a=src[i]
            for j in range(max(0,m-3*(n-i)),min(m,3*i)+1):
                e=D[i][j]
                if e>=INF: continue
                for k in range(0,4):
                    if j+k>m: break
                    v=e+s.cost(a,y[j:j+k])
                    if v<D[i+1][j+k]: D[i+1][j+k]=v; B[i+1][j+k]=k
        if D[n][m]>=INF: return INF,None
        out=[];j=m
        for i in range(n,0,-1): k=B[i][j]; out.append(y[j-k:j]); j-=k
        return D[n][m],out[::-1]
    def fit(s,data,rounds=5):
        for r in range(rounds):
            c=collections.defaultdict(collections.Counter); s.al=[]
            for prons,y in data:
                if not prons: continue
                b=min(((*s.align(p,y),p) for p in prons),key=lambda z:z[0])
                if b[1] is None or b[0]>2.2*len(b[2])+3: continue
                for a,ch in zip(b[2],b[1]): c[a][ch]+=1
                s.al.append((b[2],b[1]))
            s.c=c; s.n=collections.Counter({a:sum(v.values()) for a,v in c.items()})
        s.ctx=collections.defaultdict(collections.Counter)
        for p,al in s.al:
            for k,ch in s.keys(p,al):
                for q in k: s.ctx[q][ch]+=1
        s.tot={k:sum(v.values()) for k,v in s.ctx.items()}
    def keys(s,p,al):
        q=("^",)+tuple(p)+("$",); q2=("^",)+q+("$",)
        for i,ch in enumerate(al):
            a=q[i+1]; yield ((3,q2[i],q[i],a,q[i+2]),(4,q[i],a,q[i+2],q2[i+4] if i+4<len(q2) else "$"),(2,q[i],a,q[i+2]),(1,a,q[i+2]),(0,q[i],a)),ch
    def target(s,p,al,hi=.9,lo=.04,least=12):
        """(symbols that the dictionary's word would have here, how many places differ, places without a rule)"""
        out=[];wrong=soft=0
        for ks,ch in s.keys(p,al):
            best=None
            for k in ks:
                n=s.tot.get(k,0)
                if n<least: continue
                c=s.ctx[k]; t,v=c.most_common(1)[0]
                if best is None or v/n>best[1]: best=(t,v/n,c[ch]/n)
                if c[ch]/n>.15: best=(ch,1,1); break
            if best and best[0]!=ch and best[1]>=hi and best[2]<=lo: out+=best[0]; wrong+=1
            else:
                out+=ch
                if not best or best[2]<.5: soft+=1
        return tuple(out),wrong,soft
def data(lang,most=20000):
    D=load(lang); fr=words.freq(dict(sr="sh").get(lang,lang)); L=[]
    out=[]
    for d in D:
        e={}
        for w,p in d.items():
            if lang=="de" and w[:1].isupper(): pass
            w=low(lang,w)
            q=[x for x in p if 0<len(x)<30]
            if ok(w) and q: e.setdefault(w,set()).update(q)
        out.append(e)
    al=set().union(*out); L=sorted(al,key=lambda w:(-fr.get(w,0),w)) if fr else sorted(al)
    if fr and len(L)>most: L=[w for w in L if fr.get(w,0)>1][:most]
    return out,L[:most] if fr else random.Random(1).sample(L,min(most,len(L))),fr
def study(lang,kinds=None,most=20000,learn=9000):
    out,L,fr=data(lang,most); res={}
    for k,(l,ps) in fe.fronts().items():
        if l!=lang or kinds and k not in kinds: continue
        here=[p for p in ps if (fe.V/p).exists()]
        if not here: continue
        f=F(fe.Front(k,here[0]),lang); res[k]=(f,[])
        for d in out:
            w=[x for x in L if x in d]
            m=Model(); m.fit([(d[x],f(x)) for x in w[:learn] if f(x)]); res[k][1].append((m,d))
    return res,L,fr
TRUST={"or":{"ipad"},"uz":{"mfa"},"ar":{"mfa","wk"}}
def heard(y,t):
    """how much the two differ to the ear"""
    a,b=([(z,0) for x in q for z in ph.segs(re.sub(r"\d+$","",x))] for q in (y,t)); v=ph.cost(a,b)
    if y!=t and [re.sub(r"\d+$","",x) for x in y]==[re.sub(r"\d+$","",x) for x in t]: v=1.  # the tone
    return v
def verdict(lang,ms,f,w):
    """what the dictionaries say of a word: None if any finds it right, else (target, votes, against)"""
    T=collections.Counter(); y=f(w); seen=0; who=set()
    for (m,d),(kind,*_) in zip(ms,S[lang]):
        if w not in d or not m.al: continue
        got=[]
        for p in d[w]:
            c,al=m.align(p,y)
            if al is None: continue
            t,wrong,soft=m.target(p,al); got.append((wrong,soft,t))
        if not got: continue
        seen+=1; b=min(got)
        if b[0]==0: return None if y else None
        T[b[2]]+=1; who.add(kind)
    if not T: return None
    t,n=T.most_common(1)[0]
    if len(T)>1 or t==y or not who&TRUST.get(lang,{'wk','goog'}) or heard(y,t)<.45: return None
    return t,n,seen
if __name__=="__main__":
    for lang in sys.argv[1:]:
        t=time.time(); res,L,fr=study(lang,most=12000,learn=6000)
        for k,(f,ms) in res.items():
            bad=[(w,v) for w in L if (v:=verdict(lang,ms,f,w))]; r=random.Random(2); top=[x for x in bad][:400]
            print(lang,k,[len(m.al) for m,_ in ms],"words",len(L),"wrong",len(bad),"by two",sum(v[1]>1 for _,v in bad),f"{time.time()-t:.0f}s"," ".join(f"{w}[{''.join(f(w))}>{''.join(v[0])}]{v[1]}" for w,v in r.sample(top,min(22,len(top)))),flush=True)
