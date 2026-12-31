"""nrec.py make LANG...|score: words of the native dictionaries, spoken with and without them, as Whisper hears them"""
import json,random,sys,re,difflib,unicodedata
from pathlib import Path
B=Path(__file__).resolve().parents[2]/"build/respellings"; sys.path.insert(0,str(Path(__file__).parent))
if sys.argv[1]=="make":
    import native_pack as npack
    for p in range(3):
        out={}
        for l in sys.argv[2:]:
            d={w:x for w,x in npack.rows(l) if len(w)>(1 if l=="zh" else 3)}; fr=npack.words.freq(l); w=sorted(d,key=lambda w:-fr.get(w,0))[:36 if len(d)<80 else 72]
            random.Random(7).shuffle(w); w=w[p*12:p*12+12]; s="，" if l=="zh" else ", "; out[l]=s.join(w[:6])+(". " if l!="zh" else "。")+s.join(w[6:])+("." if l!="zh" else "。")
        json.dump(out,open(B/f"nrec{p}.json","w"),ensure_ascii=False)
else:
    S=[json.load(open(B/f"nrec{p}.json")) for p in range(3)]; res={}; sim={}
    n=lambda s:"".join(c for c in unicodedata.normalize("NFC",s.lower()) if unicodedata.category(c)[0] in "LM" or c==" ")
    for f in B.glob("nrec-*.txt"):
        for line in open(f):
            if " | " not in line: continue
            a,_,t=line.partition(" | "); l,m,p=a.split("/")[-1].removesuffix(".wav").split("-")[:3]
            want=[n(x) for x in re.split("[,.，。]",S[int(p)][l]) if x.strip()]; want=[w.strip() for w in want]; g=n(t.replace(","," ").replace("."," ").replace("，"," ")); got=g.split()+["".join(q) for q in zip(g.split(),g.split()[1:])]
            v=[max([difflib.SequenceMatcher(None,w,x).ratio() for x in got]+[0]) if l!="zh" else float(w in g) for w in want]
            res.setdefault(l,{}).setdefault(m,[]).append((sum(x>=.99 for x in v),sum(v)))
    for l,r in sorted(res.items()): print(l,{m:(sum(x for x,_ in v),round(sum(y for _,y in v),1),12*len(v)) for m,v in sorted(r.items())})
