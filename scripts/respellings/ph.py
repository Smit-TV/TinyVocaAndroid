"""Distance between sounds of different notations."""
import unicodedata, functools, re
# consonants: place (0 lips .. 10 glottis), manner, voice
PL=dict(bil=0,lab=.5,den=2,alv=2.5,pal_alv=3.5,ret=3.3,alvpal=4,pal=5,vel=6.5,uvu=7.5,pha=8.8,glo=10)
C={}
def c(s,p,m,v):
    for x in s.split(): C[x]=(PL[p],m,v)
c("p ɓ̥","bil","st",0);c("b ɓ","bil","st",1);c("t","alv","st",0);c("d ɗ","alv","st",1);c("ʈ","ret","st",0);c("ɖ ᶑ","ret","st",1)
c("c","pal","st",0);c("ɟ ʄ","pal","st",1);c("k","vel","st",0);c("ɡ g ɠ","vel","st",1);c("q","uvu","st",0);c("ɢ","uvu","st",1);c("ʔ","glo","st",0)
c("ɸ","bil","fr",0);c("β","bil","fr",1);c("f","lab","fr",0);c("v ʋ","lab","fr",1);c("θ","den","fr",0);c("ð","den","fr",1);c("s","alv","si",0);c("z","alv","si",1)
c("ʃ","pal_alv","si",0);c("ʒ","pal_alv","si",1);c("ʂ","ret","si",0);c("ʐ","ret","si",1);c("ɕ","alvpal","si",0);c("ʑ","alvpal","si",1)
c("ç","pal","fr",0);c("ʝ","pal","fr",1);c("x","vel","fr",0);c("ɣ","vel","fr",1);c("χ","uvu","fr",0);c("ħ","pha","fr",0);c("ʕ","pha","fr",1);c("h","glo","fr",0);c("ɦ","glo","fr",1)
c("m ɱ","bil","na",1);c("n","alv","na",1);c("ɳ","ret","na",1);c("ɲ","pal","na",1);c("ŋ ɴ","vel","na",1)
c("l ɫ","alv","la",1);c("ɭ","ret","la",1);c("ʎ","pal","la",1);c("ʟ","vel","la",1);c("ɬ","alv","la",0)
c("ɹ r ɾ","alv","rh",1);c("ɻ ɽ","ret","rh",1);c("ʁ ʀ","uvu","rh",1)
c("j","pal","gl",1);c("w ʍ","bil","gl",1);c("ɥ","pal","gl",1);c("ɰ","vel","gl",1)
V={}  # height 0 closed..3 open, back 0..2, round
for s,h,b,r in [("i",0,0,0),("ɪ ᵻ",.45,.25,0),("y",0,0,1),("ʏ",.45,.25,1),("e",1,0,0),("ø",1,0,1),("ɛ",1.8,0,0),("œ",1.8,.1,1),("æ",2.4,.1,0),("a",2.9,.7,0),("ɶ",3,0,1),
  ("ɨ",0,1,0),("ʉ",0,1,1),("ɘ",1,1,0),("ɵ",1,1,1),("ə",1.4,1,0),("ɚ",1.4,1,0),("ɜ",1.7,1,0),("ɝ",1.7,1,0),("ɞ",1.7,1,1),("ɐ",2.4,1,0),
  ("ɯ",0,2,0),("u",0,2,1),("ʊ",.45,1.8,1),("ɤ",1,2,0),("o",1,2,1),("ʌ",2,1.7,0),("ɔ",1.8,2,1),("ɑ",3,1.6,0),("ɒ",2.7,2,1)]:
    for x in s.split(): V[x]=(h,b,r)
MAN={("st","fr"):.6,("st","si"):.6,("fr","si"):.35,("st","na"):.8,("fr","gl"):.5,("la","rh"):.5,("rh","gl"):.6,("la","gl"):.6,("na","la"):.7,("rh","fr"):.8,("st","rh"):.7}
@functools.lru_cache(None)
def segs(sym):
    """a symbol of a front end as a tuple of base letters"""
    out=[]
    for ch in unicodedata.normalize("NFD",sym):
        if ch in C or ch in V: out.append(ch)
        elif ch=="ʲ": pass
    return tuple(out)
@functools.lru_cache(None)
def d(a,b):
    if a==b: return 0.
    if a in C and b in C:
        (p,m,v),(q,n,w)=C[a],C[b]
        if m==n=="rh": return .1
        if m==n=="gl": return .4
        x=min(.75,abs(p-q)*.22)+(.35 if v!=w else 0)+(0 if m==n else MAN.get((m,n),MAN.get((n,m),.85)))
        if {a,b}=={"w","v"} or {a,b}=={"w","ʋ"}: return .25
        if {a,b} in ({"ʔ","h"},): return .6
        if a in "hɦ" and b in "xχħ" or b in "hɦ" and a in "xχħ": return .2
        return min(1.3,x)
    if a in V and b in V:
        (p,m,v),(q,n,w)=V[a],V[b]
        x=abs(p-q)*.33+abs(m-n)*.33+(.15 if v!=w else 0)
        if a in "əɚ" or b in "əɚ": x*=.75
        return min(1.,x)
    if {a,b}<= {"w","u","ʊ","o"} : return .15
    if {a,b}<= {"j","i","ɪ","e","y"}: return .15
    if a in "ɚɝ" and b in C or b in "ɚɝ" and a in C: return 1.0
    return 1.5
def gap(x,prev,native):
    """cost of a sound that is in one of the two only; native: it is said and should not be"""
    if x==prev: return .1
    if x in "ʔ": return .3 if native else .15
    if x in "ɪʊ" and prev in V: return .25
    if x in "jwiu" and prev in V: return .35
    if x in "ə": return .5
    if x in "ɹrɾ" and prev in V: return .45
    if x in "hɦ": return .5
    return .9 if x in V else 1.
def cost(target,said):
    """target, said: lists of (segment, stressed)"""
    n,m=len(target),len(said)
    p=[0.]
    for j in range(m): p.append(p[-1]+gap(said[j][0],said[j-1][0] if j else "",True))
    for i in range(n):
        q=[p[0]+gap(target[i][0],target[i-1][0] if i else "",False)]
        a=target[i]
        for j in range(m):
            b=said[j]
            e=d(a[0],b[0])
            if a[0] in V and b[0] in V and a[1]!=b[1]: e+=.12
            q.append(min(p[j]+e,p[j+1]+gap(a[0],target[i-1][0] if i else "",False),q[j]+gap(b[0],said[j-1][0] if j else "",True)))
        p=q
    return p[m]
NST=str.maketrans({'E':'ɛ','N':'ŋ','S':'ʃ','2':'ø','9':'œ','@':'ə','A':'ɑ','O':'ɔ','Q':'ɒ','6':'ɐ','D':'ð','R':'ʁ','r':'ʁ','{':'æ','V':'ʌ','&':'æ'})
SKIP={"<bos>","<eos>","<sil>",".","。","<period>","$","_","|"}
def said(phones):
    """what Front gives as [(segment, stressed)]; a space inside is '#'"""
    out=[];mark=False
    for s,t in phones:
        if s in SKIP: continue
        if s.startswith("nst"): s=s[4:].translate(NST)
        s=re.sub(r"^en/","",s)
        if s in ("<sp>"," "): out.append(("#",0)); continue
        if s in ("ˈ","ˌ"): mark=s=="ˈ"; continue
        x=segs(s)
        st=1 if (t==1 or mark) else 0
        for y in x: out.append((y,st if y in V else 0))
        if any(y in V for y in x): mark=False
    while out and out[-1][0]=="#": out.pop()
    while out and out[0][0]=="#": out.pop(0)
    return out
_d=d
def d(a,b,_d=_d):  # noqa
    if a=="#" or b=="#": return 1.5
    return _d(a,b)
_g=gap
def gap(x,prev,native,_g=_g):  # noqa
    if x=="#": return .7
    return _g(x,prev,native)
