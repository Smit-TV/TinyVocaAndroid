"""out/*.json -> .tvd files and their entries for index.json"""
import sys,json,hashlib
from build_en import *
sys.path.insert(0,str(ROOT/"scripts"))
from make_dictionaries import write_tvd
from tvf import lexicon
D=OUT.parent/"tvd"; D.mkdir(exist_ok=True)
KIND={"en-words":("english-words","English words","Английские слова"),"en-names":("english-names","English names and brands","Английские имена и названия")}
def pack(lang,kind):
    rows=[r for r in json.loads((OUT/f"{lang}-{kind}.json").read_text()) if r[2] and r[1]]
    if len(rows)<100: return None
    if lang=="sr":  # Serbian is written in Latin letters too
        own=words.freq("sh"); en_=words.freq("en"); wp=set(words.wiki("hbs_latn_broad"))
        rows=[r for r in rows if r[0] not in wp and (own.get(r[0],0)<en_[r[0]]-1 and own.get(r[0],0)<4 or r[0] in ALWAYS)]
    ident,name,ru=KIND[kind]; not_=[]
    if lang in AGAIN: ident+=AGAIN[lang]
    words_={}
    if 1:
        S=Search(lang) if lang!="be" else None; n=len(rows[0][1]); kinds=[f.kind.removeprefix("fork:") for f in S.F] if S else ["be"]
        assert len(kinds)==n,(kinds,n)
        use=[]
        for i in range(n):
            better=sum(r[1][i]-r[3][i]>.1 for r in rows)/len(rows); worse=sum(r[3][i]-r[1][i]>.05 for r in rows)/len(rows)
            (use if better>.2 and better>worse else not_).append(i)
        if not use: return None
        top=dict(zh=1.6,ja=.95,ko=.8).get(lang,.6)
        for w,a,x,b in rows:
            p=sum(a[i] for i in use)/len(use); q=sum(b[i] for i in use)/len(use)
            if x!=w and q<=p-(.3 if lang in STRICT else .15) and (p>=.45 or lang not in STRICT) and q<top and (len(use)<2 or max(b[i]-a[i] for i in use)<.15): words_[w]=x
        not_=[kinds[i] for i in not_]
    n=len(words_)
    if not_: words_["#not"]=" ".join(not_)
    f=D/f"{lang}-{ident}.tvd"; write_tvd(f,words_); t=lexicon.Dictionary(f)
    assert all(t.get(k)==v for k,v in words_.items())
    t.close()
    return f"{lang}-{ident}",dict(language=lang,name=name,name_ru=ru,kind="respell",needs={"respell":1},license="CC BY-SA 4.0",
      author="Made from the CMU Pronouncing Dictionary, Wiktionary and wordfreq",
      url="https://github.com/Smit-TV/TinyVocaResources/blob/main/dictionaries/NOTICE.txt",entries=n,size=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()),not_
#: voices that already say most English words well: only what they say badly
STRICT=set("it es id de fi ar".split())
#: a published dictionary that has been changed gets a new id
AGAIN=dict(ar="-2")
#: a listening test showed no gain
LEFT_OUT=set("bg th vi si ta kn ml mr pa or sd mni te bn ckb ku da nl mg tr fr de".split())
if __name__=="__main__":
    idx={}
    for p in sorted(OUT.glob("*.json")):
        lang,_,kind=p.stem.partition("-")
        if kind not in KIND or lang in LEFT_OUT: continue
        r=pack(lang,kind)
        if not r: print(p.stem,"nothing"); continue
        idx[r[0]]=r[1]; print(r[0],r[1]["entries"],r[1]["size"],"not:",r[2],flush=True)
    (OUT.parent/"new_index.json").write_text(json.dumps(idx,ensure_ascii=False,indent=1))
