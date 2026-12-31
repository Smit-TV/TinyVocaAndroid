"""Letters for the sounds of English in the languages of the voices; several spellings of a sound are choices, the usual one first."""
import unicodedata, re
KEYS="p b t d k g f v T D s z S Z tS dZ m n N l r w j h i I eI E ae A O oU U u V @ 3 aI aU OI".split()
CONS=set(KEYS[:24])
FROM={"ɡ":"g","θ":"T","ð":"D","ʃ":"S","ʒ":"Z","tʃ":"tS","dʒ":"dZ","ŋ":"N","ɹ":"r","ʔ":"t","iː":"i","ᵻ":"I","ɪ":"I","eɪ":"eI","ɛ":"E","æ":"ae","ɑː":"A","ɔ":"O","ɔː":"O","oː":"O","oʊ":"oU",
      "ʊ":"U","uː":"u","ʌ":"V","ɐ":"@","ə":"@","ɚ":"3","ɜː":"3","aɪ":"aI","aʊ":"aU","ɔɪ":"OI"}
MANY={"iə":"i @","ɑːɹ":"A r","ɔːɹ":"O r","oːɹ":"O r","ɪɹ":"I r","ɛɹ":"E r","ʊɹ":"U r","aɪɚ":"aI 3","aɪə":"aI @","əl":"@ l","n̩":"@ n"}
IPA=dict(p="p",b="b",t="t",d="d",k="k",g="ɡ",f="f",v="v",T="θ",D="ð",s="s",z="z",S="ʃ",Z="ʒ",tS="tʃ",dZ="dʒ",m="m",n="n",N="ŋ",l="l",r="ɹ",w="w",j="j",h="h",i="i",I="ɪ",eI="eɪ",E="ɛ",ae="æ",A="ɑ",O="ɔ",
         oU="oʊ",U="ʊ",u="u",V="ʌ",aI="aɪ",aU="aʊ",OI="ɔɪ")
IPA["@"]="ə";IPA["3"]="ɚ"
LET=dict(p="p",b="b",t="td",d="d",k="ckqx",g="gx",f="fpg",v="vf",T="t",D="t",s="scxz",z="zsx",S="sct",Z="sgz",tS="ct",dZ="jgd",m="m",n="nk",N="n",l="l",r="rw",w="wuo",j="yiu",h="hw")
def align(word,keys):
    """for each sound the letters it is written with (a rough guess)"""
    n,m=len(keys),len(word); INF=1e9
    best=[[INF]*(m+1) for _ in range(n+1)]; back={}; best[0][0]=0
    for i in range(n+1):
        for j in range(m+1):
            x=best[i][j]
            if x>=INF: continue
            if j<m and x+.6<best[i][j+1]: best[i][j+1]=x+.6; back[i,j+1]=(i,j)
            if i<n:
                k=keys[i]
                if x+.8<best[i+1][j]: best[i+1][j]=x+.8; back[i+1,j]=(i,j)
                if j<m:
                    c=word[j]; ok=(c in LET[k]) if k in CONS else c in "aeiouy"
                    e=0 if ok else 2
                    if x+e<best[i+1][j+1]: best[i+1][j+1]=x+e; back[i+1,j+1]=(i,j)
    out=[""]*n; i,j=n,m
    while (i,j)!=(0,0):
        a,b=back[i,j]
        if a<i and b<j: out[a]=word[b]
        i,j=a,b
    return out
def english(phones,word):
    """dizione's sounds of an English word -> [(key, stressed, letter)]"""
    r=[]
    for x,t in phones:
        for k in (MANY[x].split() if x in MANY else [FROM.get(x,x)]):
            r.append((k,1 if t==1 and k not in CONS and not any(y[1] and y[3]==id(x) for y in r) else 0,x,id(x)))
    letters=align(word,[ "t" if x=="ɾ" else k for k,_,x,_ in r])
    out=[]
    for (k,s,x,_),c in zip(r,letters):
        if x=="ɾ": k="d" if c=="d" else "t"
        if k=="A" and c=="o": k="O"
        if k not in IPA: return None
        out.append((k,s,c))
    return out
def table(text,base=None):
    t=dict(base or {})
    for x in text.split():
        k,v=x.split("=",1); t[k]=["" if y=="_" else y for y in v.split("/")]
    return t
L0=table("p=p b=b t=t d=d k=k/c/qu g=g/gu f=f v=v T=t D=d s=s/ss z=z/s S=sh Z=zh tS=ch dZ=j m=m n=n N=ng/n l=l r=r w=w/u j=y/i h=h i=i I=i eI=ei/e E=e ae=a/e A=a O=o oU=o/ou U=u u=u V=a @=a/e/i/o/u 3=er aI=ai aU=au OI=oi")
T={
"es":table("T=z/t D=d z=s/z S=sh/ch Z=y/sh tS=ch dZ=y/ll N=n/ng w=w/hu/u j=y/i/ll h=j ae=a V=a/o eI=ei/ey aI=ai/ay OI=oi/oy 3=er/or r=r/rr",L0),
"it":table("k=c/ch/k g=g/gh S=sc/sci/sh Z=g/gi/j tS=c/ci dZ=g/gi z=s/z s=s/ss j=i/j w=u/w/v h=h N=n/ng ae=e/a t=t/tt",L0),
"pt":table("S=x/ch Z=j tS=tch/ch/t dZ=dj/d s=s/ss/ç T=t/f D=d/z h=rr/r/h w=u/w j=i/y N=n/ng/m E=é/e/ê O=ó/o/ô ae=é/a/á oU=ou/ô/o eI=ei/ê l=l m=m n=n 3=er/êr/or/ar t=t/te d=d/de",L0),
"fr":table("p=p/pe b=b/be t=t/te/tte d=d/de k=k/que/c/qu g=g/gue/gu f=f/fe v=v/ve s=s/sse/ss/c z=z/ze/s S=ch/che Z=j/ge tS=tch/tche dZ=dj/dge m=m/me/mme n=n/ne/nne N=ng/ngue l=l/le/ll r=r/re w=w/ou/u j=y/i/ï h=h i=i/î I=i eI=é/ey/ei/eille E=è/e/ê ae=a/â A=a/â O=o/au oU=o/ô/au U=ou u=ou V=a/eu/o @=e/eu/a/o/i 3=eur/er/eure aI=aï/aille/ay aU=aou/ao/au OI=oï/oy",L0),
"nl":table("k=k/c S=sj/sh/ch Z=zj/j tS=tsj/ch dZ=dzj/dj j=j g=g/gk/k T=t/s z=z/s N=ng/n u=oe U=oe/u i=ie/i I=i eI=ee/ey/ei/e E=e ae=e/a A=a/aa O=o/oo oU=oo/o/oow V=u/a @=e/a/o/i 3=er/ur/eur aI=ai/aj/ij aU=au/ou OI=oi/oj w=w/oe",L0),
"de":table("k=k/ck/c w=w/u v=w/v T=t/ss/s D=d/s s=s/ss/ß/c z=s/z S=sch/sh Z=sch/j tS=tsch/ch dZ=dsch/j j=j/i N=ng/n i=ie/i/ih I=i/ie eI=ee/eh/ei/ey E=e/ä/ee ae=ä/e/a A=a/ah O=o/oh/oo oU=oh/o/oo U=u/uh u=uh/u/oo V=a/ah @=e/a/o/i/ö 3=er/ör/ör aI=ei/ai aU=au OI=oi/eu t=t/tt p=p/pp l=l/ll m=m/mm n=n/nn",L0),
"pl":table("k=k g=g v=w s=s S=sz Z=ż/rz tS=cz dZ=dż w=ł/u j=j/i h=h T=t/f/s D=d N=ng/n I=y/i eI=ej ae=e/a oU=oł/o/ou V=a @=e/a/y/o/i 3=er aI=aj aU=au/ał OI=oj z=z",L0),
"tr":table("k=k g=g s=s S=ş Z=j tS=ç dZ=c w=v/u j=y v=v z=z T=t/s D=d/z eI=ey ae=e/a oU=o/ov V=a @=ı/a/e/i/o 3=ır/er/ör aI=ay aU=av/au OI=oy",L0),
"fi":table("k=k g=g/k s=s S=š/sh Z=ž/zh tS=tš/ch dZ=dž/j w=v/u j=j z=z/s N=ng/nk i=i/ii eI=ei/ee ae=ä/a A=a/aa O=o/oo oU=ou/o u=uu/u V=a @=ö/e/a/i/o 3=ör/er aI=ai aU=au OI=oi",L0),
"sw":table("k=k g=g s=s z=z T=th/t D=dh/z N=ng/ng' eI=ei/e oU=ou/o 3=a/er/e",L0),
"mg":table("k=k g=g s=s z=z S=s/sh Z=j/z tS=ts/ch dZ=j/dz w=o/w u=o U=o O=ô/o oU=ô/o j=i/y V=a @=a/e/i/ô 3=er/a aI=ay/ai aU=ao/au OI=ôy/oy N=ng/n",L0),
"lg":table("k=k g=g s=s z=z S=s/sh Z=z/j tS=c/ch N=ŋ/ng r=r/l T=s/t D=z/d i=ii/i u=uu/u A=aa/a O=oo/o oU=o/oo 3=a/er",L0),
"uz":table("k=k g=g s=s z=z T=t/s D=d/z Z=j/z w=v/u h=h/x A=a/o ae=e/a O=o/o‘ oU=o‘/ou V=a @=a/e/i/o 3=er aI=ay aU=au OI=oy eI=ey",L0),
"id":table("k=k g=g s=s z=z S=sy/s Z=z/j tS=c T=t D=d E=é/e/è eI=é/ei ae=è/é/a oU=o/ou @=e/a/o/i",L0),
"ku":table("k=k g=g s=s z=z S=ş Z=j tS=ç dZ=c j=y i=î I=i eI=ey/ê E=ê/e ae=e/a oU=o U=u u=û V=e/a @=e/i/a 3=er/ir aI=ay aU=aw OI=oy",L0),
"ckb":table("p=پ b=ب t=ت d=د k=ک g=گ f=ف v=ڤ T=س/ت D=ز/د s=س z=ز S=ش Z=ژ tS=چ dZ=ج m=م n=ن N=نگ l=ل r=ر w=و j=ی h=ھ/ه i=ی I=ی/_ eI=ەی/ێ E=ێ/ە ae=ە/ا A=ا O=ۆ oU=ۆ U=و u=وو V=ە/ا @=ە/_/ا 3=ەر aI=ای aU=او OI=ۆی"),
"da":table("k=k S=sj/sh Z=sj tS=tj/ch dZ=dj/j j=j w=v/w z=s T=t eI=ej/ey ae=æ/a E=e/æ A=a O=å/o oU=ou/å/o V=a/ø @=e/a/o 3=er/ør aI=aj/ej aU=av/au OI=øj/oj N=ng i=i u=u",L0),
"sr":table("p=п b=б t=т d=д k=к g=г f=ф v=в T=т/с D=д/з s=с z=з S=ш Z=ж tS=ч dZ=џ m=м n=н N=нг l=л r=р w=в/у j=ј h=х i=и I=и eI=еј E=е ae=е/а A=а O=о oU=о/оу U=у u=у V=а @=е/а/о/и 3=ер aI=ај aU=ау OI=ој"),
"be":table("p=п b=б t=т d=д k=к g=ґ/г f=ф v=в T=т/с D=д/з s=с z=з S=ш Z=ж tS=ч dZ=дж m=м n=н N=нг l=л/ль r=р w=ў/у/в j=й/ь h=х i=і/ы I=і/ы eI=эй/ей E=э/е ae=э/а A=а O=о oU=о/оў U=у u=у V=а @=э/а/о/ы 3=эр/ер aI=ай aU=аў OI=ой"),
"kk":table("p=п b=б t=т d=д k=к g=г f=ф v=в T=т/с D=д/з s=с z=з S=ш Z=ж tS=ч dZ=дж m=м n=н N=нг/ң l=л r=р w=у/в j=й h=х/һ i=и I=и/і eI=эй E=э/е ae=э/ә/а A=а O=о oU=оу/о U=у u=у V=а @=э/а/о/ы 3=эр/ер aI=ай aU=ау OI=ой"),
"ru":table("p=п b=б t=т d=д k=к g=г f=ф v=в T=т/с D=д/з s=с z=з S=ш Z=ж tS=ч dZ=дж m=м n=н N=нг l=л/ль r=р w=у/в j=й h=х i=и I=и/ы eI=эй E=э/е ae=э/а A=а O=о oU=оу/о U=у u=у V=а @=э/а/о/ы 3=эр/ер aI=ай aU=ау OI=ой"),
"el":table("p=π b=μπ t=τ d=ντ k=κ g=γκ f=φ v=β T=θ D=δ s=σ z=ζ S=σ/σι Z=ζ/ζι tS=τσ dZ=τζ m=μ n=ν N=νγκ/ν l=λ r=ρ w=ου/γου j=γι/ι h=χ i=ι I=ι eI=έι/εϊ E=ε ae=α/ε A=α O=ο oU=οου/ο U=ου u=ου V=α @=ε/α/ο/ι 3=ερ aI=άι/αϊ aU=άου/αου OI=όι/οϊ"),
}
ACC={"es":dict(zip("aeiou","áéíóú")),"pt":dict(zip("aeiou","áéíóú")),"it":dict(zip("aeiou","àèìòù")),"el":dict(zip("αειου","άέίόύ"))}
MA="\u064e";KA="\u0650";DA="\u064f";SU="\u0652"
# Arabic scripts: the sign of a vowel after a consonant; how a word begins with it
T["ar"]=table("p=ب b=ب t=ت d=د k=ك g=ج/غ/ق f=ف v=ف T=ث D=ذ s=س z=ز S=ش Z=ج tS=تش dZ=ج m=م n=ن N=نج/نغ/ن l=ل r=ر w=و j=ي h=ه")
T["ar"].update({"i":[KA+"ي"],"I":[KA,KA+"ي"],"eI":[MA+"ي"+SU,KA+"ي"],"E":[KA,MA],"ae":[MA,MA+"ا"],"A":[MA+"ا"],"O":[DA+"و",DA],"oU":[DA+"و",MA+"و"+SU],"U":[DA],"u":[DA+"و"],"V":[MA],"@":[MA,KA,DA],
  "3":[KA+"ر",MA+"ر"],"aI":[MA+"اي",MA+"ي"+SU],"aU":[MA+"او",MA+"و"+SU],"OI":[DA+"وي"]})
T["fa"]=table("p=پ b=ب t=ت d=د k=ک g=گ f=ف v=و T=ت/س D=د/ز s=س z=ز S=ش Z=ژ tS=چ dZ=ج m=م n=ن N=نگ l=ل r=ر w=و j=ی h=ه/ح")
T["fa"].update({"i":["ی"],"I":["ی",KA],"eI":[KA+"ی","ی"],"E":[KA,""],"ae":[MA,""],"A":["ا"],"O":["ا",DA,"و"],"oU":[DA,"و",DA+"و"],"U":["و"],"u":["و"],"V":["ا",MA,""],"@":[KA,MA,"",DA],"3":[KA+"ر","ر"],"aI":["ای"],"aU":["ائو","او"],"OI":["وی",DA+"ی"]})
T["ur"]=table("p=پ b=ب t=ٹ d=ڈ k=ک g=گ f=ف v=و T=تھ D=د/ڈ s=س z=ز S=ش Z=ژ/ج tS=چ dZ=ج m=م n=ن N=نگ l=ل r=ر w=و j=ی h=ہ")
T["ur"].update({"i":[KA+"ی","ی"],"I":[KA,""],"eI":["ے","ی"],"E":[MA+"ی","ی",""],"ae":[MA+"ی","ی",MA],"A":["ا"],"O":["ا","و"],"oU":["و"],"U":[DA],"u":[DA+"و","و"],"V":[MA,""],"@":["",MA,KA,"ا"],"3":["ر",MA+"ر"],"aI":["ائی","ائ"],"aU":["اؤ"],"OI":["وائے","وئ"]})
# Hebrew with vowel points and without
T["he"]=table("p=פּ/פ b=בּ/ב t=ט d=ד k=ק g=ג f=פֿ/פ v=ו/ב T=ת' D=ד s=ס z=ז S=שׁ/ש Z=ז' tS=צ'/טש dZ=ג' m=מ n=נ N=נג l=ל r=ר w=וו/ו j=י h=ה i=ִי/י I=ִי/י eI=ֵיי/יי E=ֶ/_ ae=ֶ/א A=ָא/א O=וֹ/ו oU=וֹ/ו U=וּ/ו u=וּ/ו V=ָא/א @=ֶ/_/ָ/א 3=ֶר/ר aI=ַיי/יי aU=ָאוּ/או OI=וֹי/וי")
# Brahmic scripts: (alone, after a consonant)
def brahmi(cons,vowels,virama,final):
    t=table(cons); 
    for x in vowels.split():
        k,v=x.split("="); t[k]=[tuple("" if z=="_" else z for z in y.split(",")) for y in v.split("/")]
    t["virama"],t["final"]=virama,final
    return t
T["hi"]=brahmi("p=प b=ब t=ट d=ड k=क g=ग f=फ़/फ v=व T=थ D=द s=स z=ज़ S=श Z=ज़/श tS=च dZ=ज m=म n=न N=ंग/ङ l=ल r=र w=व j=य h=ह",
  "i=ई,ी I=इ,ि eI=ए,े E=ए,े/ऐ,ै ae=ऐ,ै/ए,े A=आ,ा O=ऑ,ॉ/ओ,ो oU=ओ,ो U=उ,ु u=ऊ,ू V=अ,_ @=अ,_/ए,े/ऑ,ॉ/इ,ि 3=अर,र aI=आइ,ाइ aU=आउ,ाउ OI=ऑइ,ॉइ","्",False)
T["sa"]=brahmi("p=प b=ब t=ट d=ड k=क g=ग f=फ v=व T=थ D=द s=स z=ज S=श Z=ज tS=च dZ=ज m=म n=न N=ङ्ग/ङ् l=ल r=र w=व j=य h=ह",
  "i=ई,ी I=इ,ि eI=ए,े E=ए,े ae=आ,ा/ए,े A=आ,ा O=ओ,ो oU=ओ,ो U=उ,ु u=ऊ,ू V=अ,_ @=अ,_/ए,े/ओ,ो/इ,ि 3=अर्,र् aI=आइ,ाइ/ऐ,ै aU=आउ,ाउ/औ,ौ OI=ओइ,ोइ","्",True)
T["gu"]=brahmi("p=પ b=બ t=ટ d=ડ k=ક g=ગ f=ફ v=વ T=થ D=ધ/દ s=સ z=ઝ S=શ Z=ઝ/શ tS=ચ dZ=જ m=મ n=ન N=ંગ/ઙ l=લ r=ર w=વ j=ય h=હ",
  "i=ઈ,ી I=ઇ,િ eI=એ,ે E=એ,ે/ઍ,ૅ ae=ઍ,ૅ/એ,ે A=આ,ા O=ઑ,ૉ/ઓ,ો oU=ઓ,ો U=ઉ,ુ u=ઊ,ૂ V=અ,_ @=અ,_/એ,ે/ઓ,ો/ઇ,િ 3=અર,ર aI=આઇ,ાઇ aU=આઉ,ાઉ OI=ઑઇ,ૉઇ","્",False)
T["bn"]=brahmi("p=প b=ব t=ট d=ড k=ক g=গ f=ফ v=ভ T=থ D=দ s=স/ছ z=জ/য S=শ Z=জ tS=চ dZ=জ m=ম n=ন N=ং/ঙ্গ l=ল r=র w=ওয়/উ j=য়/ই h=হ",
  "i=ই,ি/ঈ,ী I=ই,ি eI=এই,েই/এ,ে E=এ,ে ae=অ্যা,্যা/এ,ে A=আ,া O=অ,_/ও,ো oU=ও,ো U=উ,ু u=উ,ু/ঊ,ূ V=আ,া @=আ,া/এ,ে/অ,_/ও,ো/ই,ি 3=আর,ার aI=আই,াই aU=আউ,াউ OI=অয়,য়/ওই,োই","্",True)
T["te"]=brahmi("p=ప b=బ t=ట d=డ k=క g=గ f=ఫ v=వ T=థ D=ద s=స z=జ S=ష/శ Z=జ tS=చ dZ=జ m=మ n=న N=ంగ l=ల r=ర w=వ j=య h=హ",
  "i=ఈ,ీ I=ఇ,ి eI=ఏ,ే E=ఎ,ె ae=యా,్యా/ఆ,ా A=ఆ,ా O=ఆ,ా/ఒ,ొ/ఓ,ో oU=ఓ,ో U=ఉ,ు u=ఊ,ూ V=అ,_ @=అ,_/ఎ,ె/ఒ,ొ/ఇ,ి 3=అర్,ర్ aI=ఐ,ై/ఆయ్,ాయ్ aU=ఔ,ౌ OI=ఆయ్,ాయ్/ఒయి,ొయి","్",True)
LETTERKEY=dict(a="A",e="E",i="I",o="O",u="U",y="I")
def write(lang,keys,choice):
    """the word of the chosen spellings"""
    t=T[lang]
    if "virama" in t:
        out="";open_=False
        for n,((k,_,_),c) in enumerate(zip(keys,choice)):
            if k in CONS:
                if open_: out+=t["virama"]
                out+=t[k][c]; open_=not t[k][c].endswith((t["virama"],"ং"))
                if k=="N" and lang=="bn" and t[k][c]=="ং": open_=False
            else:
                a,b=t[k][c]; ends=k=="3" or b.endswith(t["virama"])
                if open_:
                    out+=b if k!="3" else b
                else: out+=a
                open_=k=="3" and not out.endswith(t["virama"])
        if open_ and t["final"] and not (lang=="bn"): out+=t["virama"]
        return out
    parts=[t[k][c] for (k,_,_),c in zip(keys,choice)]
    if lang in("ar","fa","ur"):
        out="";prev=False
        for (k,_,_),p in zip(keys,parts):
            if k in CONS:
                if lang=="ar" and prev: out+=SU
                out+=p; prev=lang=="ar"
            else:
                if not out or not prev and lang=="ar" and out[-1] in "ايو"+SU:  # begins with a vowel, or two of them
                    a="إ" if p[:1]==KA else "أ"
                    if lang!="ar": a="آ" if p[:1]=="ا" else "ا"
                    if lang!="ar" and p[:1]=="ا": p=p[1:]
                    if lang!="ar" and out: a="ئ"
                    if lang!="ar" and p[:1]=="": a="ا"
                    out+=a+p
                else: out+=p
                prev=False
        return unicodedata.normalize("NFC",out)
    if lang=="ckb":
        out=""
        for (k,_,_),p in zip(keys,parts):
            if k not in CONS and not out and p: p="ئ"+p
            out+=p
        return out
    if lang=="el": return re.sub("σ$","ς","".join(parts))
    if lang=="he": return "".join(parts)
    return "".join(parts)
