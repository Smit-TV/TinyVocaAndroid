"""rec.py make|score: words of the new English dictionaries, spoken with and without them, as Whisper hears them (word recall)"""
import json,random,sys,re,difflib
from pathlib import Path
B=Path(__file__).resolve().parents[2]/"build/respellings"; D=B/"out"
STRICT='-s' in sys.argv; L=[x for x in sys.argv[2:] if x!='-s']
if sys.argv[1]=="make":
    for p in range(3):
        out={}
        for l in L:
            r=json.load(open(D/f"{l}-en-words.json")); r=[x[0] for x in r if len(x[0])>4 and x[2] and x[2]!=x[0] and sum(x[1])-sum(x[3])>(.3 if STRICT else .15)*len(x[1]) and (not STRICT or sum(x[1])>=.45*len(x[1]) and sum(x[3])<.6*len(x[1]))][:1500]
            random.seed(p); w=random.sample(r,12); out[l]=", ".join(w[:6])+". "+", ".join(w[6:])+"."
        json.dump(out,open(B/f"rec{p}.json","w"))
else:
    S=[json.load(open(B/f"rec{p}.json")) for p in range(3)]; res={}
    for f in B.glob("rec-*.txt"):
        for line in open(f):
            n,_,t=line.partition(" | "); _,l,m,p=n.split("-"); want=re.findall("[a-z]+",S[int(p)][l].lower()); got=re.findall("[a-z]+",t.lower())
            res.setdefault(l,{}).setdefault(m,[]).append(sum(max([difflib.SequenceMatcher(None,w,g).ratio() for g in got]+[0])>=.8 for w in want))
    for l,r in sorted(res.items()): print(l,{m:(sum(v),12*len(v)) for m,v in sorted(r.items())})
