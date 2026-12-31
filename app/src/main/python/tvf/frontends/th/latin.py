"""Tiny Voca Fast for Android: a word in Latin letters as a Thai speaker says it, in the notation of syllables.py. From Xajja TTS (Eggchad;
Apache-2.0), code/tinyfront/src/latin.rs, in Python; the rules are those of Elovitz et al. (1976), rewritten there."""
import functools
import re

# left[letters]right=sounds, the first that fits wins. _ edge of the word, # one or more vowel letters, : any number of consonants,
# ^ one consonant, + e i y, % a last e er ers es ed ing, (abc) one of these letters.
_RULES = (
    '_[are]_=7 #:[ary]_=7rI [air]=A [are]_=A #:[ard]_=Rd #:[ar]_=7 w[arr]=Wr w[ar]=W [arr]=Ar [ar]#=Ar [ar]=7 [augh]=W [au]=W [aw]=W [ai]=E '
    '[ay]a=7y [ay]=E [alk]=Wk [all]_=Wl [all]=all [al](td)=Wl [alm]=7m [alf]_=7f #:[al]_=al _:[able]=Ebql [able]_=ebql #:[age]_=ej #:[ages]_=ej '
    '[ange]_=Enj _[ange]l=Enje [a]nger=E [aste]_=Est #:[ate]_=Et #:[ace]_=es [aph]=7f [a]s(tpk)=7 [a]ss=7 w[a](ts)=W wh[a]t=W qu[a]=W _:[a]_=7 '
    '#:[a]_=7 [a]^%=E [a]^el_=E [a]^ic_=E [a]^i#=E [a]^ion=E [a]ti=E [a]ci=E _[a]^i=A _[a]^#=a _:[a]^a_=7 #:[a]^r#=7 #:[an]_=an #:[a]^#=7 '
    '#:[as]_=at [a]=A [bb]=bb [b]t_= [b]=b _[ch]r=k [ch]r=k [ch](lm)=k te[ch]=k s[ch]=k [chael]_=kql [ch]=C [cial]=S4l [cia]=Sa [cio]=Sa '
    '[ck]#=kk [ck]=k [cc]+=ks [cc]=kk [cqu]=kw s[c]+= [c]+=s [c]=k [dge]_=j [dg]=j [dd]=dd [d]=d #:[e]_= _:[e]_=I (td)[ed]_=ed #:[ed]_=d '
    '#:[es]_=z [eer]=4 #:[ea]_=4 [ear]_=4 [ear]^=R [eau]=O [eather]=eDR br[ea]k=E gr[ea]t=E [ealth]=elT h[ea]d=e br[ea]d=e d[ea]d=e [ea]=I '
    '[ee]=I [eigh]=E [ei]=I _[eu]=yU r[eu]=U [eu]=8 (rlj)[ew]=U [ew]=8 _[ey]=1 k[ey]=I #:[ey]_=I [ey]=E #:[ery]_=RrI _:[ere]_=4 wh[ere]=A '
    '[eri]#=IrI [err]=er [ers]_=R [er]#=er [er]=R [e]ve(nr)=e [ette]_=et [eye]=1 #:[e]ge_=e [e]^e_=I [e]nd_=E r[e]s=E [e](t)er_=I [e]^i#=I '
    '_r[e]^#=I _d[e]^#=I _b[e]^#=I [e]ople=I g[eorge]=Wj [eo]=IO [e]=e [ff]=ff [f]=f _[gh]=g [ght]=t [gh]= [gg]=gg [gu]+=g [ge]t=ge _[g]i(rfv)=g '
    '[gn]_=n _[gn]=n r[g]er=g [g]+=j [g]=g [h]#=h [h]y=h [h]= [igh]=1 [ign]_=1n [ild]_=1ld [ind]_=1nd [ique]_=Ik _:[ie]_=1 #:[ie]_=I #:[ies]_=I '
    '[ie]nd=E [iew]=8 #:[ier]_=4 [ie]=I #:[ive]_=if l[ine]_=1n g[ine]_=in #:[ine]_=In #:[ice]_=is #:[ism]_=isum [irr]=ir _:[ire]=1R _:[ir]us=1r '
    '[ir]#=ir [ir]=R _[i]de=1 _:[i]o=1 _:[i]ant=1 sh[io]n=a [io]n_=4 [io]ns_=4 _:[i]_=1 #:[i]_=I [i]^%=1 [i]^le_=1 _:[i]^al_=1 _:[i]^a_=I '
    '_m[i]c=1 [izz]=its [i]=i [j]=j _[kn]=n [kk]=kk [k]=k [ll]#=ll [ll]=l ^[le]_=ql ^[les]_=ql [l]=l [mm]#=mm [mb]_=m _[mc]=mxk [m]=m [nge]_=nj '
    '[ng]_=N a[ng]er=nj [nger]_=NR e[ng]+=nj [ng](aeioulr)=Ng [ng]=N [nk]=Nk [nx]=Nks [nc]t=Nk [nn]=nn [n]=n [ook]#=ukk [ook]=uk [ood]=ud '
    'f[oot]=ut [oor]=W [oo]=U [oar]=W [oa]=O [oe]_=O [oi]=3 [oy]#=Oy [oy]=3 [ought]=Wt [ough]=O _:t[our]=6 [our]=W #:[ous]_=at [ould]=ud '
    '[oup]=up [ouble]=abbql y[ou]=U t[ou]ch=a c[ou]ntr=a [ou]=2 [ow]er=2 [own]_=2n _(cwnh)[ow]=2 (bcrd)[ow](ndb)=2 [ow]=O #:[or]_=R #:[ors]_=R '
    '[ore]_=W w[or]^=R [orr]=Wr [or]=Wr [old]=Old [oll]_=Ol [ost]_=Ost m[o]th=a br[o]th=a _[o]th=a _c[ome]_=am s[ome]_=am d[one]_=an _[one]_=wan '
    'l[ove]=af _[over]=OwR m[ove]=Uf m[o]n(dekt)=a t[on]_=an s[on]_=an [o]^%=O [o]^en=O [o]ti=O [o]ci=O [o]^o=O [o]^a_=O [o]^al_=O [o]^us=O '
    '[o]_=O _pr[o]f=O [o]^i=o _:[o]^#=O _:[o](pbtdgkc)(lr)=O [o]=o [ph]=f [pp]=pp _[ps]=s _[p]ro^e_=p _[p]ro=P [p]=p [que]_=k [qu]=kw [q]=k '
    '(tb)[re]_=R (tb)[res]_=R [rr]=r [rh]=r [r]=r [ssion]_=sSan [sion]=San [sh]=S (mnlrwy)[s]_= (gbdv)[s]_=z [ss]=ss [s]=s s[tion]_=Can '
    '[tion]=San [tial]=S4l s[tal]_=tal [tal]_=Tal [tch]=C _[the]_=Dq [th]er=D [th]=T [tt]=tt s[t]en_= s[tle]_=ql [ture]_=CR [tur](ae)=CR [t]=t '
    '_[uni]=yUni [ue]_=U [ui]t=U b[ui]=i [uy]=1 [ure]_=6 [ur]^=R [ur]_=R [urr]=ar [u]ll=u _p[u]t_=u _:(mcphf)[u]^#=8 (mp)[u]^#=8 _[u]^#=yU '
    '[u]^%=U [u]bl=a [u]^^=a [u]^_=a [u]=U [v]=v [wr]=r [wh]o=h [wh]=w [w]=w _[x]=s [x]=ks _[y]#=y _:[y]_=1 #:[y]_=I p[y]th=1 _:[y]^#=1 [y]#=y '
    '[y]=i [zz]_=s [zz]#=ts [z]=z')
_WORDS = (
    'adidas=7did7s admin=xtmin african=xffrikan aids=Ed albert=xlbRt album=xlbam alpha=xlf7 amazon=AmEsWn angeles=xnjqlIs anthony=xntonI '
    'asia=ESI7 award=awWd baby=bEbI bangkok=bxNkok beautiful=b8tiful beauty=b8tI beta=bEt7 biden=b1dqn bitcoin=bit|k3 blackpink=blxk|piNk '
    'blockchain=blok|CEn body=bodI brandy=barandI brazil=br7sil buffet=buffE busan=PUs7n business=bitsinet busy=bisI cafe=k7fE card=g7d '
    'cartoon=g7tUn casino=k7sinO catherine=kxTqrIn center=senTR centre=senTR champion=CxmpIan champions=CxmpIan charles=C7l chat=Cxt '
    'chelsea=CelsI china=C1n7 chocolate=Cokk7let christ=kr1t christmas=kritsam7t climate=kl1met college=kolet color=kallR colour=kallR '
    'comment=kommen content=konTen copy=goppI corona=kOrOn7 crypto=kripTO daniel=dAnIal database=d7t7|bEs david=dEwit digital=ditjiTal do=dU '
    'does=dat download=d2n|lOd dr=doktR einstein=1nst1n elizabeth=ilis7bet england=iNlAn enough=inaf ethereum=iTIriam europe=yUrop '
    'express=ekpres father=f7dR ferrari=ferr7rI firefox=f1|fok flavor=flEwR follow=folO football=futbon gemini=jemin1 germany=jRmanI giga=gig7 '
    'give=gif gmail=jI|mEl gone=gon has=hxs have=hxf heart=h7t hospital=hospiTWl huawei=h6wE idol=1dWl ielts=1El image=immet island=1lAn '
    'italy=itAlI item=1tem japan=jqpAn javascript=j7w7|skrip jesus=jIsat jisoo=jIsU kilo=gilO kilometer=gilOmet krungthai=gruN|t1 lady=lEdI '
    'laugh=l7f lazada=l7s7d7 lewis=luit linkedin=liNk|in linux=linuk login=lok|in louis=luit machine=mxtSIn madrid=mxtrit magazine=mxkk7sIn '
    'mai=m1 makro=mxkkrO malaysia=m7lESI7 maria=m7rI7 mazda=m7sd7 mc=mxk mcdonald=mxkdonal mcdonalds=mxkdonal mercedes=mRsEdet '
    'messenger=mxtsenjR michelle=miSel microsoft=m1krOsoft motor=mWtR movie=mUwI mr=mistR mrs=missis ms=mis nano=n7nO nato=n7tO netflix=net|flik '
    'nike=n1kI nissan=nisan none=nan official=offitSial omicron=OmikrWn once=wans openai=Opqn|E|1 paper=PEpR paris=p7ris party=P7tI '
    'pattaya=patTay7 paypal=pE|pAl people=pIpql pepsi=PepsI peter=PItR phuket=pUket piano=PianO pinterest=pinterest play=plEy '
    'playstation=plE|stESan pop=Pop porsche=PWt poster=pOttR private=pr1wet process=prOses pump=Pam queue=k8 radar=rEd7 ready=redI real=rIAl '
    'research=rIsRC resort=rIsWt rough=raf safari=saf7rI said=set salad=salat samsung=samsuN sarah=s7r7 says=set school=sa|kUl science=s1en '
    'sean=SWn seoul=sOl server=sRfwR shopee=SoppI special=spetSial spotify=spottif1 st=sen steak=stek stephen=stIwen stereo=stRriO steven=stIwen '
    'sugar=sukk7 tablet=txbllet telegram=teligrAm thai=t1 thailand=t1|lAn that=dxt there=dA they=dE this=dis though=dO through=TrU to=tU '
    'toefl=TOfql tokyo=cOk4w tough=taf toyota=cOyOt7 trump=Tram two=tU uber=UbR ubuntu=UbUntU ultimate=altimet united=yUn1tet update=ap|dEt '
    'upload=ap|lOd vietnam=wIatn7m vivo=vIvO was=wot what=wot whatsapp=wots|xp where=wA who=hU woman=wuman women=wimen world=wRl xbox=ek|bok '
    'xiaomi=s4wmI')
_TAILS = (
    'ball=bol board=bWd book=buk box=boks card=k7d day=dE field=fIl ford=fWd fruit=frut hub=hab house=h2s land=lAn line=l1n mail=mEl man=mAn '
    'mark=m7k net=net park=p7k phone=fOn place=plEs port=PWt shop=Sop ship=Sip side=s1d site=s1t soft=soft stone=stOn store=stW time=t1m top=top '
    'tooth=tUT tube=tUb ware=wA way=wE wood=wud word=wRd work=wRk')
_LETTERS = "ʔeː1 biː1 siː1 diː1 ʔiː1 ʔeːf4 tɕiː1 ʔeːtɕʰ4 ʔaj1 tɕeː1 kʰeː1 ʔɛːl1 ʔem1 ʔen1 ʔoː1 pʰiː1 kʰiw1 ʔaː1 ʔeːs4 tʰiː1 juː1 wiː1 dap2.bɤn3.juː1 ʔek4 waːj1 sɛt3".split()
_DIGITS = "suːn5 nɯŋ2 sɔːŋ5 saːm5 siː2 haː3 hok2 tɕet2 pɛːt2 kaːw3".split()
_PLACES = ("", "sip2", "rɔːj4", "pʰan1", "mɯːn2", "sɛːn5")
_VOWELS = dict(zip("IiEeAxa7RqOoWuU123468", "iː i eː e ɛː ɛ a aː ɤː ɤ oː ɔ ɔː u uː aj aw ɔːj ia ua iw".split()))
_WORD = dict(entry.split("=") for entry in _WORDS.split())
_TAIL = [entry.split("=") for entry in _TAILS.split()]


def _pattern(signs, back):
    """One side of a rule as a regular expression, for the text after the letters or, backwards, for that before them."""
    parts = re.findall(r"\([^)]*\)|.", signs)
    out = ""
    for part in parts[::-1] if back else parts:
        out += {"#": "[aeiouy]++", ":": "[^aeiouy_]*+", "^": "[^aeiouy_]", "+": "[eiy]", "%": "(?:e_|er_|ers_|es_|ed_|ing_)"}.get(part) or (
            "[" + part[1:-1] + "]" if part[0] == "(" else re.escape(part))
    return re.compile(out)


def _rules():
    rules = {}
    for left, letters, right, said in re.findall(r"(\S*?)\[(\w+)\](\S*?)=(\S*)", _RULES):
        rules.setdefault(letters[0], []).append((letters, _pattern(left, True), _pattern(right, False), said))
    return rules


_RULE = _rules()


def _sounds(word):
    w = "_" + word + "_"
    out, i = "", 1
    while i < len(w) - 1:
        back = w[i - 1::-1] + "_" * 8
        for letters, left, right, said in _RULE.get(w[i], ()):
            if w.startswith(letters, i) and right.match(w[i + len(letters):] + "_" * 8) and left.match(back):
                out += said
                i += len(letters)
                break
        else:
            i += 1
    return out


def _has_vowel(word):
    return any(c in "aeiouy" for c in word)


def pieces(word):
    """iPhone: i Phone, ChatGPT: Chat GPT, LINEPay: LINE Pay, MP3: MP 3, McDonald's: Mc Donalds"""
    b = word.replace("'", "").replace("\u2019", "") + "  "
    out = []
    for i, c in enumerate(b[:-2]):
        if not (c.isascii() and c.isalnum()):
            continue
        a, d, e = b[i - 1] if i else " ", b[i + 1], b[i + 2]
        if (not (a.isascii() and a.isalnum()) or c.isdigit() != a.isdigit()
                or c.isupper() and (a.islower() or a.isupper() and d.islower() and (d != "s" or e.islower()))):
            out.append("")
        out[-1] += c
    return out


def _spelled(p):
    """Said letter by letter: one letter, no vowel, up to 3 capitals, 4 to 6 capitals that cannot be said as a word (UCLA, HTML)"""
    v = [c in "aeiouy" for c in p.lower()]
    if len(p) == 1 or not any(v):
        return True
    if not p.isupper() or len(p) > 6:
        return False
    runs = "".join("v" if x else "c" for x in v)
    longest = max(map(len, runs.split("v")))
    start, end = runs.index("v"), runs[::-1].index("v")
    odd = (start > 1 and p[1] not in "HLRW" and p[0] != "S"
           or start == 0 and not v[1] and not (v[2] if len(v) > 2 else True) and p[0] in "UIAE" and p[1] not in "NS")
    return len(p) <= 3 or longest > 2 or end > 1 and p[-2] not in "SRNL" or odd or p.startswith("US")


def _number(p):
    """1 to 999,999 as a number, otherwise digit by digit"""
    if len(p) > 6 or p[0] == "0":
        return [_DIGITS[int(c)] for c in p]
    out = []
    for i, x in enumerate(map(int, p)):
        place = len(p) - 1 - i
        if x == 0:
            continue
        if x == 1 and place == 0 and len(p) > 1:
            out.append("ʔet2")
            continue
        if x == 2 and place == 1:
            out.append("jiː3")
        elif not (x == 1 and place == 1):
            out.append(_DIGITS[x])
        if place:
            out.append(_PLACES[place])
    return out


@functools.lru_cache(maxsize=1024)
def read(word):
    """The syllables of the word, one list for each part that is said as a word of its own: letter names, [i][Phone], [note][book]"""
    out = []
    for p in pieces(word):
        if len(p) > 2 and p[-1] == "s" and p[:-1].isupper() and p[:-1].isalpha():
            p = p[:-1]  # CEOs, PCs
        low = p.lower()
        if p[0].isdigit():
            out.append(_number(p))
        elif low in _WORD and (len(p) > 3 or low != p and p[1:] == low[1:] or low == p):
            out += map(_syllables, _WORD[low].split("|"))
        elif _spelled(p):
            out += [_LETTERS[ord(c) - 97].split(".") for c in low]
        else:
            out += _sound_out(low)
    return [part for part in out if part]


def _sound_out(low):
    for tail, said in _TAIL:
        head = next((h for h in (low[:-len(tail)] if low.endswith(tail) else None, low[:-len(tail) - 1] if low.endswith(tail + "s") else None) if h is not None), None)
        if head is not None and len(head) > 2 and _has_vowel(head):
            head = low[:low.rindex(tail)]
            return [*(map(_syllables, _WORD[head].split("|")) if head in _WORD else [_syllables(_sounds(head))]), _syllables(said)]
    return [_syllables(_sounds(low))]


def _pair(a, b):
    """Onset pairs that Thai speakers keep in loanwords. Others get a short a between them (sa-top, tha-wit)."""
    return b == "r" and a in "pPbtdkgfT" or b == "l" and a in "pPbkgf" or b == "w" and a in "kg"


class _Syllable:
    def __init__(self, onset, v, after_s=False, extra=False, twin=False):
        self.onset, self.v, self.coda, self.after_s, self.extra, self.twin = onset, v, "", after_s, extra, twin


def _syllables(s):
    y, run = [], ""
    for i, c in enumerate(s):
        if c not in _VOWELS:
            run += c
            continue
        following = s[i + 1] if i + 2 == len(s) else ""
        keep = 2 if len(run) > 1 and _pair(run[-2], run[-1]) else min(len(run), 1)
        coda, onset = run[:len(run) - keep], run[len(run) - keep:]
        if y:
            last = y[-1]
            if not run and last.v in "Ii" and c in "a7Aq":
                last.v = "4"  # i + a = ia: me-dia
                continue
            if len(run) == 1 and following == "N" and c == "i" and run not in "lrwyh":
                coda += run  # -ing: trai-ning = train.ning
            twin = bool(coda) and coda[-1:] == onset[:1]
            after_s = coda[-1:] == "s" or twin
            nasal_s = len(coda) > 1 and coda[-1] == "s" and coda[-2] in "mnNp"
            last.coda = coda[:-1] if nasal_s else coda
            if nasal_s:
                y.append(_Syllable("s", "a", extra=True))
            y.append(_Syllable(onset, c, after_s, twin=twin))
        else:
            y += [_Syllable(k, "a", extra=True) for k in coda]
            y.append(_Syllable(onset, c, coda[-1:] == "s"))
        run = ""
    if y:
        y[-1].coda = run
    else:
        y = [_Syllable(k, "a") for k in run]
    return [_thai(y, i) for i in range(len(y))]


_ONSETS = {"P": "p", "c": "t", "g": "k", "v": "w", "z": "s", "S": "tɕʰ", "Z": "tɕʰ", "C": "tɕʰ", "j": "tɕ", "y": "j", "N": "ŋ", "D": "d", "r": "r",
           **{c: c for c in "wsbdfhmnl"}}
_CODAS = {"m": "m", "n": "n", "l": "n", "N": "ŋ", "w": "w", "y": "j", "h": "", **dict.fromkeys("pbfvP", "p"), "k": "k", "g": "k"}


def _thai(y, i):
    s, first, last = y[i], i == 0, i + 1 == len(y)
    one = sum(not x.extra for x in y) == 1
    onset = ""
    plain = s.after_s or not first and len(s.onset) < 2  # no breath inside a word: com-piu-ter
    for k, c in enumerate(s.onset):
        if c == "p":
            onset += "p" if plain and s.v != "8" else "pʰ"
        elif c == "t":
            onset += "t" if plain else "tʰ"
        elif c == "k":
            onset += "k" if plain and s.onset[1:2] != "r" and s.v != "E" else "kʰ"
        elif c == "T":
            onset += "tʰ" if k == 0 else "t"
        else:
            onset += _ONSETS.get(c, "r")
    if not onset:
        onset = "w" if not first and y[i - 1].v == "2" and not y[i - 1].coda else "ʔ"
    # the final sound: the first consonant that is not r or l; l alone is n; nothing after a glide
    coda, dead = "", False
    c = s.coda.replace("r", "")
    if len(c) > 1 and c[0] == "l":
        c = c[1:]
    if c:
        coda = _CODAS.get(c[0], "t")
        dead = coda in ("p", "t", "k") or last and any(x in "ptkfvsTCS" for x in c[1:])  # bank, tent
        if s.v in "1238":
            dead, coda = any(x in "ptkfvsTCS" for x in c), ""
    stop, v = coda in ("p", "t", "k"), s.v  # the length of the vowel from its place
    if v == "A" and (stop and (coda != "t" or i + 1 < len(y) and y[i + 1].twin) or dead and not stop):
        v = "x"
    elif v == "e" and not coda:
        v = "E"
    elif v == "o" and coda in ("", "n"):
        v = "W"
    long, glide = v not in "ieaxqou", v in "1238"
    dead = dead or not coda and not long
    low = onset in ("p", "b", "t", "d", "k", "ʔ", "tɕ") or len(onset) == 2 and onset.isascii() and onset[0] in "pbtdk"
    weak = (not coda and (v in "RI" or v == "7" and len(y) < 3) or v == "q" or v == "i" and coda == "ŋ"
            or v == "a" and coda == "n" and s.onset[-1:] in ("S", "C") or v == "O" and not coda and onset in ("t", "k"))
    end = last and not one
    if not dead:
        tone = 3 if end and weak else 1
    elif not coda and not glide:
        tone = 2 if low or onset == "s" else 4
    elif glide or coda and not stop:
        tone = 4
    elif long and low:
        tone = 2
    elif end and long:
        tone = 3
    elif end and (low or coda == "k" and v == "i"):
        tone = 2
    else:
        tone = 4
    return f"{onset}{_VOWELS[v]}{coda}{tone}"
