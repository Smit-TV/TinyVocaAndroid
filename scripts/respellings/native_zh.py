import sys,json,collections,time,multiprocessing,re,unicodedata,random
from native import *
T0=time.time()
TM={"\u0304":"1","\u0301":"2","\u030c":"3","\u0300":"4"}
def num(s):
    t="5";o=""
    for c in unicodedata.normalize("NFD",s):
        if c in TM: t=TM[c]
        elif c=="\u0308": o=o[:-1]+"v"
        else: o+=c
    return o+t
han=lambda w: all("\u4e00"<=c<="\u9fff" for c in w)
PY={}
for l in open(SRC/"oth/pinyin.txt",encoding="utf-8"):
    if l[0]=="#" or ":" not in l: continue
    w,p=l.split(":",1); p=[num(x) for x in p.split("#")[0].split()]
    if han(w) and len(w)==len(p): PY.setdefault(w,set()).add(tuple(p))
IP=collections.defaultdict(set)
TI={"˥˥":"1","˧˥":"2","˨˩˦":"3","˥˩":"4"}
for l in open(SRC/"ipa/zh_hans.txt",encoding="utf-8"):
    w,p=l.rstrip("\n").split("\t")
    for q in p.split(","):
        s=q.strip().strip("/").split()
        if han(w) and len(s)==len(w): IP[w].add(tuple(s))
MF=collections.defaultdict(set)
for l in open(SRC/"mfa/mandarin_china_mfa.dict",encoding="utf-8"):
    a=l.rstrip("\n").split("\t"); w=a[0]
    if not han(w): continue
    syl=[];cur=""
    for x in a[-1].split():
        cur+=x
    MF[w].add(a[-1])
CH=collections.defaultdict(collections.Counter)   # readings of a character in the phrases
for w,ps in PY.items():
    for p in ps:
        for c,x in zip(w,p): CH[c][x]+=1
# the other source's syllables in pinyin
mp=collections.defaultdict(collections.Counter)
for w,ps in IP.items():
    if w in PY and len(PY[w])==1 and len(ps)==1:
        for x,y in zip(next(iter(ps)),next(iter(PY[w]))): mp[x][y]+=1
mp={x:c.most_common(1)[0][0] for x,c in mp.items()}
print("phrases",len(PY),len(IP),"syllables",len(mp),"both",sum(w in IP for w in PY),f"{time.time()-T0:.0f}s",flush=True)
fr=words.freq("zh")
def bare(p): return tuple(x[:-1] for x in p)
def agree(w):
    """the reading both have; the tones of 一 and 不 and the light tone may differ"""
    a=PY[w]; b={tuple(mp.get(x,"?") for x in q) for q in IP.get(w,())}
    if not b: return None
    for p in a:
        for q in b:
            if all(x==y or x[:-1]==y[:-1] and (c in "一不" or "5" in (x[-1],y[-1])) for c,x,y in zip(w,p,q)): return p,q
MONO={}
for c,k in CH.items():
    x,n=k.most_common(1)[0]
    if n>=30 and n==sum(k.values()) and x[-1]!="5" and fr.get(c,0)>3: 
        if fr.get(c,0)>fr.get(MONO.get(x,""),0): MONO[x]=c
print("syllables with an unambiguous character",len(MONO))
FR=[]
def init():
    for k,(l,ps) in fe.fronts().items():
        h=[p for p in ps if (fe.V/p).exists()]
        if l=="zh" and h: FR.append((k,F(fe.Front(k,h[0]),"zh")))
def one(w):
    a=agree(w)
    if not a: return w,None,{}
    p,q=a; cs=list(w); r={}
    pos=[i for i,c in enumerate(w) if c not in "一不" and p[i][-1]!="5" and q[i][-1]!="5" and len(CH[c])>1 and p[i] in MONO and MONO[p[i]]!=c]
    if not pos: return w,None,{}
    use=set()
    for i in pos:
        put=lambda y: "".join(y if j==i else c for j,c in enumerate(w))
        x=put(MONO[p[i]]); n=0
        for k,f in FR:
            y=f(w)
            if f(x)==y: continue
            if any(f(put(MONO[z]))==y for z in CH[w[i]] if z!=p[i] and z in MONO): r.setdefault(k,[]).append(i); n+=k!="fork:zh_po"
        if n>1: use.add(i)
    if not use: return w,None,{}
    x="".join(MONO[p[i]] if i in use else c for i,c in enumerate(w))
    return w,x,{k:(" ".join(f(w)),r.get(k,[])," ".join(f(x))) for k,f in FR}
if __name__=="__main__":
    L=[w for w in PY if 2<=len(w)<=6 and w in IP and any(len(CH[c])>1 for c in w)]; print("to check",len(L),flush=True)
    if len(sys.argv)>1: L=random.Random(1).sample(L,int(sys.argv[1]))
    cx=multiprocessing.get_context("fork")
    with cx.Pool(int(os.environ.get("N","8")),init) as P: res=[x for x in P.imap(one,L,chunksize=40) if x[1]]
    (N/"res").mkdir(exist_ok=True); (N/"res/zh_raw.json").write_text(json.dumps(res,ensure_ascii=False))
    n=collections.Counter(k for _,_,d in res for k,v in d.items() if v[1]); print(len(res),n,f"{time.time()-T0:.0f}s")
    for w,x,d in random.Random(3).sample(res,min(30,len(res))): print(w,x,PY[w],{k:v[0]+" > "+v[2] for k,v in d.items() if v[1]} and {k:v[0]+" > "+v[2] for k,v in list(d.items()) if v[1]}.popitem(),sum(bool(v[1]) for v in d.values()))
