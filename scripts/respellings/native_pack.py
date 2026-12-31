"""res/LANG.json -> tvd/LANG-native-words.tvd and new_index.json. npack.py [show N]"""
import sys,json,hashlib,re,random,collections,os
sys.path[:0]=[str(p) for r in [__import__("pathlib").Path(__file__).resolve().parents[2]] for p in (r/"scripts/respellings",r/"scripts",r/"app/src/main/python")]
from pathlib import Path
from make_dictionaries import write_tvd
from tvf import lexicon
import words
N=Path(__file__).resolve().parents[2]/"build/respellings/native"; D=N/"tvd"; D.mkdir(parents=True,exist_ok=True)
NAME=dict(hi=("Hindi","хинди"),fr=("French","французского языка"),nl=("Dutch","нидерландского языка"),de=("German","немецкого языка"),es=("Spanish","испанского языка"),it=("Italian","итальянского языка"),pl=("Polish","польского языка"),
 pt=("Portuguese","португальского языка"),bn=("Bangla","бенгальского языка"),ur=("Urdu","урду"),gu=("Gujarati","гуджарати"),mr=("Marathi","маратхи"),ta=("Tamil","тамильского языка"),si=("Sinhala","сингальского языка"),ml=("Malayalam","малаялам"),
 el=("Greek","греческого языка"),be=("Belarusian","белорусского языка"),bg=("Bulgarian","болгарского языка"),zh=("Chinese","китайского языка"),th=("Thai","тайского языка"),id=("Indonesian","индонезийского языка"),da=("Danish","датского языка"),
 fi=("Finnish","финского языка"),ar=("Arabic","арабского языка"),fa=("Persian","персидского языка"),he=("Hebrew","иврита"),te=("Telugu","телугу"),vi=("Vietnamese","вьетнамского языка"),ko=("Korean","корейского языка"))
NAME["or"]=("Odia","ория")
WIKI="Wiktionary"; MFA="Montreal Forced Aligner"; CV="VoxCommunis"; IPA="ipa-dict"; GO="Google language resources"
SRC=dict(hi=(WIKI,CV),fr=(MFA,WIKI,IPA),nl=(WIKI,IPA),de=(MFA,WIKI),es=(MFA,WIKI),it=(WIKI,CV),pl=(MFA,WIKI),pt=(MFA,WIKI),bn=(GO,WIKI),ur=(WIKI,CV),gu=(WIKI,),mr=(WIKI,),ta=(MFA,WIKI),si=(GO,WIKI),ml=(WIKI,),el=(WIKI,CV),be=(WIKI,),bg=(MFA,WIKI),
 zh=("phrase-pinyin-data",IPA),th=(MFA,WIKI),id=(WIKI,CV),da=(WIKI,),fi=(WIKI,IPA),ar=(MFA,WIKI),fa=(WIKI,IPA),he=(WIKI,),ko=(MFA,WIKI,IPA)); SRC["or"]=(IPA,)
TWO=set("fr de es".split())
vow=lambda s: sum(c in "aeiouɛɔəɨɑɐʊɪʌøœyɯæ" for c in s)
DROP=dict(de="richtungen kap double owen",fa="لغو حزین مجد اولو هوی قرا گنده فدائی عیان میانجیگری دلم",es="files ahre cowboy crowdfunding scout brownie blackout eileen viedma",pt="apodrecimento leciono vitivinicultura pentatleta ubiquidade contiguidade interseccionalidade amnésia repto toxidez pechinchar trilingue submodelo hena hanseníase internet helsinque hanói ninjutsu amontillado cátion hashi cagliari arguição",it="strozzino cofondatrice inps plumcake freudiano ouverture compostezza ca",nl="liken bewuster vietnam wijngaarden",pl="miękkiej miękki zewnętrznie zewnętrzne",
 ur="قلع رجعت سمع اوکاش سپنے روان مترجم متلی رخشان میانوالی زنخا دھوندھر شہرتوں شہرتیں ابھلاش استھ کرخندار بکھراو ٹکراو بلکہ یوراگوئے عنصر امرا نہتے نہتا نہتی نخستین صوابی ہواؤں ہوائیں ہڑبڑاہٹ ونشج موزمبیق",ta="ஃஸ் அஃதே நாஸ்தா பஃறுளி கெளதம்",mr="अथर्ववेद")
#: front ends that take the letters as they are
NOT=dict(pt="pt_bc")
HE=set("חייט אגס הלוואי אהרן עובדיה פריט מזכרת משאב אלכסנדריה אהד סנפיר בימה מכחול פלזמה כבאי מחבת כנסיה פלטינה אחשורוש זנגביל פענח קדשנו קיווי התמכר סקוטיה טרנסניסטריה גולית צנים כורכום בהוטן הלחיץ כריסטמס רמונים שכחן קדקוד השכים דלפון ריכל נרמל קמבריה אנטיכריסטוס כיחד כיזב אשכים השתכנז אבוד".split())
def keep(l,w,x,d):
    v=[z for k,z in d.items() if z[2] and k.removeprefix('fork:') not in NOT.get(l,'').split()]
    if not v: return False
    votes=max(z[2] for z in v); y,t=v[0][0],v[0][1]
    if l in TWO and votes<2 or len(w)<3 or w in DROP.get(l,"").split(): return False
    if l=="he": return w in HE
    if l=="el": return "εια" in w.replace("ειε","εια") and ("ia" in t or "ies" in t)
    if l=="it": return y.replace("ŋ","n")!=t.replace("ŋ","n")
    if l=="id": return votes>1 or re.sub("tʃ","k",y)==t or re.sub("tʃ",'',y)==t
    if l=="ta": return not ("ʈr" in y and "ʈr" not in t)
    if l=="si": return not ("ɹuɹ" in t or "ewn" in t or "ewm" in t or "aɪ" in y and "aɪ" not in t)
    if l=="or": return not ("ଜ୍ଞ" in w or "ୱ" in w or "ୃ" in w or "଼" in w)
    return True
def rows(l):
    if l=="zh":
        r=json.loads((N/"res/zh_raw.json").read_text()); return [(w,x) for w,x,d in r if "菌" not in w and "熨" not in w]
    r=json.loads((N/f"res/{l}.json").read_text()); en=set()
    p=N.parent/"tvd"
    ds=[lexicon.Dictionary(f) for f in p.glob(f"{l}-english-*.tvd")]
    return [(w,x) for w,x,d in r if keep(l,w,x,d) and not any(k.get(w) for k in ds)]
def pack(l):
    R=rows(l); n=len(R); W=dict(R)
    if n<20: return n
    if l in("zh","th"):
        F=collections.defaultdict(list)
        for w,x in R: F[w[:2]].append(f"{w}={x}")
        W={k:" ".join(v) for k,v in F.items()}; W["#first"]="".join(sorted({k[0] for k in W}))
    if l in NOT: W['#not']=NOT[l]
    f=D/f"{l}-native-words.tvd"; write_tvd(f,W); t=lexicon.Dictionary(f); assert all(t.get(k)==v for k,v in W.items()); t.close(); a=SRC[l]
    lic="CC BY-SA 4.0" if WIKI in a else "CC BY 3.0" if l=="zh" else "CC BY-SA 4.0" if l=="or" else "CC BY 4.0"
    return dict(language=l,name=f"{NAME[l][0]} words",name_ru=f"Слова {NAME[l][1]}",kind="respell",needs={"respell":1},license=lic,author="Made from "+", ".join(a[:-1])+(" and " if len(a)>1 else "")+a[-1],
      url="https://github.com/Smit-TV/TinyVocaResources/blob/main/dictionaries/NOTICE.txt",entries=n,size=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
if __name__=="__main__":
    idx={}
    for f in D.glob("*"): f.unlink()
    for l in sorted({p.stem.split("_")[0] for p in (N/"res").glob("*.json") if "zh2" not in p.name}):
        if l not in SRC or l in ('th','ml','ar','fi','he','bg') or l in sys.argv[1:]: continue
        e=pack(l)
        if isinstance(e,int): print(l,"only",e); continue
        idx[f"{l}-native-words"]=e; print(l,e["entries"],e["size"],e["license"])
    (N/"new_index.json").write_text(json.dumps(idx,ensure_ascii=False,indent=1))
