"""English sounds in Hangul, katakana, Chinese characters and Vietnamese syllables, by the usual ways of writing foreign names."""
from spell import CONS
V5=dict(i="i",I="i",E="e",ae="a",A="a",O="o",U="u",u="u",V="a")
def syllables(keys):
    """[(consonants, vowel or None, letter)]: each vowel with the consonants before it; the last may lack a vowel"""
    out=[];c=[]
    for k,s,l in keys:
        if k in CONS: c.append(k)
        else: out.append((c,k,l)); c=[]
    return out,c
# ---- Korean
ON=dict(p="ㅍ",b="ㅂ",t="ㅌ",d="ㄷ",k="ㅋ",g="ㄱ",f="ㅍ",v="ㅂ",T="ㅅ",D="ㄷ",s="ㅅ",z="ㅈ",S="ㅅ",Z="ㅈ",tS="ㅊ",dZ="ㅈ",m="ㅁ",n="ㄴ",N="ㅇ",l="ㄹ",r="ㄹ",h="ㅎ",w="ㅇ",j="ㅇ")
LL="ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"; VV="ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"; TT=" ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
def hang(l,v,t=" "): return chr(0xAC00+(LL.index(l)*21+VV.index(v))*28+TT.index(t))
KV=dict(i="ㅣ",I="ㅣ",eI="ㅔ이",E="ㅔ",ae="ㅐ",A="ㅏ",O="ㅗ",oU="ㅗ",U="ㅜ",u="ㅜ",V="ㅓ",aI="ㅏ이",aU="ㅏ우",OI="ㅗ이")
KV["3"]="ㅓ"
AT=dict(a="ㅓ",e="ㅓ",i="ㅣ",o="ㅓ",u="ㅓ",y="ㅣ")
WV={"ㅏ":"ㅘ","ㅐ":"ㅙ","ㅓ":"ㅝ","ㅔ":"ㅞ","ㅗ":"ㅝ","ㅜ":"ㅜ","ㅣ":"ㅟ"}; YV={"ㅏ":"ㅑ","ㅐ":"ㅒ","ㅓ":"ㅕ","ㅔ":"ㅖ","ㅗ":"ㅛ","ㅜ":"ㅠ","ㅣ":"ㅣ"}
def korean(keys):
    out=[]  # [l, v, t]
    n=len(keys); i=0
    def coda(t):
        if out and out[-1][2]==" ": out[-1][2]=t; return True
        return False
    def short(j): return j>=0 and keys[j][0] in ("I","E","ae","A","O","U","V","@")
    while i<n:
        k,_,l=keys[i]; nx=keys[i+1][0] if i+1<n else None
        if k in CONS:
            if k in "wj" and nx and nx not in CONS: i+=1; continue
            if nx and nx not in CONS:
                out.append([ON[k],None," "])
                if k=="l" and len(out)>1 and out[-2][2]==" " and i and keys[i-1][0] not in CONS: out[-2][2]="ㄹ"
                elif k=="N" and len(out)>1: coda_="ㅇ"; out[-2][2]="ㅇ"
                i+=1; continue
            if nx in("w","j") and i+2<n and keys[i+2][0] not in CONS and k not in "rl": out.append([ON[k],None," "]); i+=1; continue
            if k in "mn" and coda(dict(m="ㅁ",n="ㄴ")[k]): pass
            elif k=="N" and coda("ㅇ"): pass
            elif k=="l" and coda("ㄹ"): pass
            elif k=="r": 
                if nx is None or nx in CONS: pass
            elif k in "ptk" and short(i-1) and (nx is None or nx not in "lrmnwj") and coda(dict(p="ㅂ",t="ㅅ",k="ㄱ")[k]): pass
            elif k in ("S","tS","Z","dZ"): out.append([ON[k],"ㅣ"if k!="S" or nx is None else "ㅠ"," "])
            elif k in "wj": pass
            else: out.append([ON[k],"ㅡ"," "])
            i+=1; continue
        v=KV.get(k) or AT.get(l,"ㅓ"); tail=""
        if k=="@" and nx is None and l=="a": v="ㅏ"
        if k=="O" and l=="u": v="ㅓ"
        if k=="@" and nx=="l" and i and keys[i-1][0] in CONS and (i+2>=n or keys[i+2][0] in CONS): v="ㅡ"
        if len(v)>1: v,tail=v[0],v[1]
        p=keys[i-1][0] if i else None
        if p=="w": v=WV.get(v,v)
        elif p=="j" or p=="S": v=YV.get(v,v)
        if out and out[-1][1] is None: out[-1][1]=v
        else: out.append(["ㅇ",v," "])
        if tail: out.append(["ㅇ","ㅣ" if tail=="이" else "ㅜ"," "])
        i+=1
    return "".join(hang(a,b or "ㅡ",c) for a,b,c in out)
# ---- Japanese
KA_={"":"アイウエオ","k":"カキクケコ","s":"サシスセソ","t":"タ,ティ,トゥ,テ,ト","n":"ナニヌネノ","h":"ハヒフヘホ","m":"マミムメモ","r":"ラリルレロ","l":"ラリルレロ","g":"ガギグゲゴ","z":"ザジズゼゾ","d":"ダ,ディ,ドゥ,デ,ド",
 "b":"バビブベボ","p":"パピプペポ","S":"シャ,シ,シュ,シェ,ショ","Z":"ジャ,ジ,ジュ,ジェ,ジョ","dZ":"ジャ,ジ,ジュ,ジェ,ジョ","tS":"チャ,チ,チュ,チェ,チョ","f":"ファ,フィ,フ,フェ,フォ","v":"ヴァ,ヴィ,ヴ,ヴェ,ヴォ",
 "T":"サシスセソ","D":"ザジズゼゾ","w":"ワ,ウィ,ウ,ウェ,ウォ","j":"ヤ,イ,ユ,イェ,ヨ"}
KA_={k:(v.split(",") if "," in v else list(v)) for k,v in KA_.items()}
JV=dict(i="iー",I="i",eI="eー",E="e",ae="a",A="a",O="o",oU="oー",U="u",u="uー",V="a",aI="aイ",aU="aウ",OI="oイ"); JV["3"]="aー"
def kana(c,v): return KA_[c]["aiueo".index(v)]
def japanese(keys):
    out="";n=len(keys)
    for i,(k,_,l) in enumerate(keys):
        nx=keys[i+1][0] if i+1<n else None; pv=keys[i-1][0] if i else None
        if k in CONS:
            if nx and nx not in CONS: continue
            if k=="n" or k=="m" and nx in("p","b"): out+="ン"
            elif k=="m": out+="ム"
            elif k=="N": out+="ン" if nx in("k","g") else "ング"
            elif k=="r":
                if pv in("A","O","E","I","U","i"): out+="ー" if pv in("A","O") and not out.endswith("ー") else ("ア" if pv not in("A","O") else "")
            elif k in "wj": out+=""
            else:
                if k in("p","t","k","d","g","S","tS","dZ") and pv in("I","E","ae","U","V","@","O") and nx is None and (pv!="@" or 0): out+="ッ"
                if k=="j": continue
                out+={"t":"ト","d":"ド","tS":"チ","dZ":"ジ","S":"シュ" if pv in("ae","V","U","E","O") or nx else "シュ"}.get(k) or kana(k,"u")
            if k=="j": pass
            continue
        v=JV.get(k) or {"a":"a","e":"e","i":"i","o":"o","u":"a","y":"i"}.get(l,"a")
        c=pv if pv in CONS else ""
        if k=="@" and nx=="l" and c and c not in "wj" and (i+2>=n or keys[i+2][0] in CONS):
            out+={"t":"ト","d":"ド","S":"シュ","tS":"チ","dZ":"ジ","Z":"ジ"}.get(c) or kana(c,"u"); continue
        ppv=keys[i-2][0] if i>1 else None
        if c=="j" and ppv in CONS and ppv in("k","g","n","m","p","b","h","r","l","f","v") and v[0] in "auo":  # kyu
            r=ppv if ppv not in("f","v") else ppv
            if ppv in KA_ and ppv not in("f","v"): out+=kana(r,"i")+"ャュョ"["auo".index(v[0])]
            else: out+={"f":"フ","v":"ヴ"}[ppv]+"ャュョ"["auo".index(v[0])]
            # the consonant itself was written with u: taken back
            out=out.replace(kana(r,"u")+kana(r,"i")+"ャュョ"["auo".index(v[0])],kana(r,"i")+"ャュョ"["auo".index(v[0])]) if ppv not in("f","v") else out.replace({"f":"フ","v":"ヴ"}[ppv]*2,{"f":"フ","v":"ヴ"}[ppv])
        elif c=="N": out+="ング"[:1]+kana("g",v[0]) if False else "ン"+kana("",v[0])
        else: out+=kana(c,v[0])
        out+=v[1:]
        if k=="ae" and c in("k","g") : out=out[:-1]+KA_[c][1]+"ャ"
    return out.replace("ーー","ー")
# ---- Chinese (the characters of the usual tables for foreign names)
Z="a E @ i o u aI aU an En in aN oN".split()
ZH={k:dict(zip(Z,v.split())) for k,v in dict(
b="巴 贝 伯 比 博 布 拜 鲍 班 本 宾 邦 蓬",p="帕 佩 普 皮 波 普 派 保 潘 彭 平 庞 蓬",d="达 戴 德 迪 多 杜 代 道 丹 登 丁 当 东",t="塔 泰 特 蒂 托 图 泰 陶 坦 滕 廷 唐 通",
g="加 盖 格 吉 戈 古 盖 高 甘 根 金 冈 贡",k="卡 凯 克 基 科 库 凯 考 坎 肯 金 康 孔",f="法 费 弗 菲 福 富 法伊 福 凡 芬 芬 方 丰",v="瓦 韦 弗 维 沃 武 怀 沃 万 文 温 旺 翁",w="瓦 韦 沃 威 沃 伍 怀 沃 万 文 温 旺 翁",
s="萨 塞 斯 西 索 苏 赛 绍 桑 森 辛 桑 松",z="扎 泽 兹 齐 佐 祖 宰 佐 赞 曾 津 臧 宗",T="萨 塞 斯 西 索 苏 赛 绍 桑 森 辛 桑 松",D="扎 泽 兹 齐 佐 祖 宰 佐 赞 曾 津 臧 宗",S="沙 谢 什 希 肖 舒 夏 肖 尚 申 欣 尚 雄",Z="扎 泽 日 吉 若 茹 贾 焦 詹 真 金 章 仲",
tS="查 切 奇 奇 乔 丘 柴 乔 钱 琴 钦 昌 琼",dZ="贾 杰 奇 吉 乔 朱 贾 焦 詹 真 金 章 仲",h="哈 黑 赫 希 霍 胡 海 豪 汉 亨 欣 杭 洪",m="马 梅 姆 米 莫 穆 迈 毛 曼 门 明 芒 蒙",n="纳 内 恩 尼 诺 努 奈 瑙 南 嫩 宁 南 农",
l="拉 莱 尔 利 洛 卢 莱 劳 兰 伦 林 朗 隆",r="拉 雷 尔 里 罗 鲁 赖 劳 兰 伦 林 朗 龙",j="亚 耶 耶 伊 约 尤 亚伊 尧 延 延 因 扬 永",N="阿 埃 恩 伊 奥 乌 艾 奥 安 恩 因 昂 翁").items()}
ZH[""]=dict(zip(Z,"阿 埃 厄 伊 奥 乌 艾 奥 安 恩 因 昂 翁".split()))
ZH["l"]["@v"]="勒"; ZH["r"]["@v"]="勒"; ZH["n"]["@v"]="讷"; ZH["m"]["@v"]="默"; ZH["s"]["@v"]="瑟"; ZH["T"]["@v"]="瑟"; ZH["z"]["@v"]="泽"; ZH["D"]["@v"]="泽"; ZH["p"]["@v"]="珀"; ZH["tS"]["@v"]="彻"; ZH["dZ"]["@v"]="哲"; ZH["S"]["@v"]="舍"
ZV=dict(i="i",I="i",eI="E",E="E",ae="a",A="a",O="o",oU="o",U="u",u="u",V="a",aI="aI",aU="aU",OI="o"); ZV["3"]="@"
def chinese(keys):
    out="";n=len(keys);i=0
    while i<n:
        k,_,l=keys[i]; nx=keys[i+1][0] if i+1<n else None
        if k in CONS:
            if nx and nx not in CONS: i+=1; c=k
            else:
                if k=="r" and i and keys[i-1][0] not in CONS and keys[i-1][0] in("A","O"): pass
                elif k in("w","j"): pass
                elif k=="N": out+="恩"
                else: out+=ZH[k]["@"]
                i+=1; continue
            k,_,l=keys[i]; nx=keys[i+1][0] if i+1<n else None
        else: c=""
        v=ZV.get(k) or dict(a="a",e="@",i="i",o="o",u="@",y="i").get(l,"@")
        n2=keys[i+2][0] if i+2<n else None
        if nx in("n","m","N") and (n2 is None or n2 in CONS) and not(nx=="m" and n2 is not None and n2 not in "pb") and k not in("aI","eI","oU","OI","u"):
            f={"a":"an","E":"En","@":"En","i":"in","o":"oN" if nx=="N" else "oN","u":"oN","aU":"aN"}[v]
            if nx=="N": f={"an":"aN"}.get(f,f)
            if nx=="m" and n2 is None: out+=ZH[c][v if v!="@" else ("@v" if "@v" in ZH[c] else "@")]+"姆"
            else: out+=ZH[c][f]
            i+=2; continue
        out+=ZH[c]["@v" if v=="@" and "@v" in ZH[c] else v]
        if k=="OI": out+="伊"
        i+=1
    return out
# ---- Vietnamese: a syllable for each sound that cannot stand at an end
VO=dict(p="p",b="b",t="t",d="đ",k="c",g="g",f="ph",v="v",T="th",D="đ",s="x",z="d",S="s",Z="gi",tS="ch",dZ="gi",m="m",n="n",N="ng",l="l",r="r",w="oa",j="i",h="h")
VI=dict(i="i",I="i",eI="ây",E="e",ae="a",A="a",O="o",oU="âu",U="u",u="u",V="a",aI="ai",aU="ao",OI="oi"); VI["3"]="ơ"
SHARP=dict(zip("iueoaơâ","íúéóáớấ"))
def vietnamese(keys):
    syl=[];c=[];n=len(keys);i=0
    while i<n:
        k,_,l=keys[i]
        if k in CONS: c.append(k); i+=1; continue
        for x in c[:-1]: syl.append(VO[x]+"ờ" if x not in "wj" else ("u" if x=="w" else "i"))
        o=VO[c[-1]] if c else ""
        v=VI.get(k) or dict(a="ơ",e="ơ",i="i",o="ơ",u="ơ",y="i").get(l,"ơ")
        if o=="c" and v[0] in "ieê": o="k"
        if o in("g","ng") and v[0] in "ieê": o+="h"
        if o=="gi" and v[0]=="i": o="g"
        if c and c[-1]=="w": o={"i":"u","e":"o","a":"o","ơ":"u","â":"u","o":"u","u":""}[v[0]]; v=v if v!="i" else "y"; v="ô" if v[0]=="o" else v
        if c and c[-1]=="j": o="i" if v[0]!="i" else ""; o="d" if o else o
        c=[]; i+=1
        if i<n and keys[i][0] in("p","t","k","m","n","N","l") and (i+1==n or keys[i+1][0] in CONS) and len(v)==1:
            x=keys[i][0]; e=dict(p="p",t="t",k="c",m="m",n="n",N="ng",l="n")[x]
            if x=="k" and v=="i": e="ch"
            if x=="N" and v=="i": e="nh"
            if x in "ptk": v=SHARP.get(v,v)
            syl.append(o+v+e); i+=1; continue
        syl.append(o+v)
    for x in c: 
        if x not in "wj" and not (x=="r"): syl.append(VO[x].replace("c","c")+"ờ")
    return " ".join(syl)
DIRECT={"ko":korean,"ja":japanese,"zh":chinese,"vi":vietnamese}
