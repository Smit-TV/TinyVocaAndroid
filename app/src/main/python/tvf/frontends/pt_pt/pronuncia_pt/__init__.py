"""pronuncia-pt: texto em português europeu (pronúncia de Lisboa) para fonemas.

Regras e uma lista de excepções, sem dicionário de terceiros, sem modelos e sem
eSpeak: tudo sob Apache-2.0. Os símbolos são os do eSpeak NG para português,
que são também as etiquetas do reconhecedor de fonemas multilíngue usado no
alinhamento (facebook/wav2vec2-lv-60-espeak-cv-ft).

    >>> from pronuncia_pt import fonemas
    >>> fonemas("O pão quente.")
    'u ˈpɐ̃ʊ̃ ˈkẽtɨ .'

Lê as duas grafias: a de antes do Acordo de 1990 («acção», «óptimo»), com as
consoantes mudas caladas, e a de depois. Desde a 0.4.0, a de depois lê-se como a
de antes: «fatura», «arquiteto», «direção» passam pelo mapa ao90.tsv (feito dos
dicionários Hunspell do Natura, Universidade do Minho) e soam fáctura,
arquitécto, dirècção, com a vogal aberta que a muda dava.
"""

import re
import unicodedata

from .numeros import por_extenso

VERSAO = "0.4.6"

CONSOANTES = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "s", "z", "ʃ", "ʒ",
              "m", "n", "ɲ", "l", "ʎ", "ɾ", "ʁ", "j", "w")
VOGAIS = ("i", "e", "ɛ", "a", "ɐ", "ɔ", "o", "u", "ɨ", "ĩ", "ẽ", "ɐ̃", "õ", "ũ", "ɐ̃ʊ̃")
FONEMAS = CONSOANTES + VOGAIS
PONTUACAO = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")

_ACENTOS = {"á": ("a", "´"), "à": ("a", "`"), "â": ("a", "^"), "ã": ("a", "~"),
            "é": ("e", "´"), "ê": ("e", "^"), "í": ("i", "´"), "ó": ("o", "´"),
            "ô": ("o", "^"), "õ": ("o", "~"), "ú": ("u", "´"), "ü": ("u", "¨"), "è": ("e", "´"),
            "y": ("i", None)}
_VOZEADAS = set("bdɡvzʒmnɲlʎɾʁ")
_VOGAL_LETRA = set("aeiou")

# Palavras que as regras não acertam, ou átonas (sem acento de palavra). A sílaba
# tónica vem marcada com ˈ antes da vogal.
EXCECOES = {
    "quero": "k ˈɛ ɾ u", "quer": "k ˈɛ ɾ",
    # nomes de terra que as regras não acertam (23 Nov 2026): «Beja» com é (a regra do e antes de j dá ɐ, como em Tejo)
    "beja": "b ˈɛ ʒ ɐ",
    # átonas
    "o": "u", "a": "ɐ", "os": "u S", "as": "ɐ S", "e": "i", "é": "ˈɛ", "de": "d ɨ",
    "do": "d u", "da": "d ɐ", "dos": "d u S", "das": "d ɐ S", "que": "k ɨ", "se": "s ɨ",
    "me": "m ɨ", "te": "t ɨ", "lhe": "ʎ ɨ", "lhes": "ʎ ɨ S", "nos": "n u S", "vos": "v u S",
    "no": "n u", "na": "n ɐ", "nas": "n ɐ S", "ao": "a w", "aos": "a w S", "à": "a", "às": "a S",
    "em": "ɐ̃ j", "com": "k õ", "por": "p u ɾ", "para": "p ɐ ɾ ɐ", "pelo": "p ɨ l u",
    "pela": "p ɨ l ɐ", "pelos": "p ɨ l u S", "pelas": "p ɨ l ɐ S", "mas": "m ɐ S",
    "nem": "n ɐ̃ j", "sem": "s ɐ̃ j", "um": "ˈũ", "uns": "ˈũ S", "num": "n ũ", "numa": "n ˈu m ɐ",
    "ou": "ˈo", "lo": "l u", "la": "l ɐ", "los": "l u S", "las": "l ɐ S", "no-lo": "n u l u",
    # tónicas que as regras erram
    "muito": "m ˈũ j t u", "muita": "m ˈũ j t ɐ", "muitos": "m ˈũ j t u S", "muitas": "m ˈũ j t ɐ S",
    "ele": "ˈe l ɨ", "eles": "ˈe l ɨ S", "ela": "ˈɛ l ɐ", "elas": "ˈɛ l ɐ S",
    "este": "ˈe ʃ t ɨ", "esta": "ˈɛ ʃ t ɐ", "estes": "ˈe ʃ t ɨ S", "estas": "ˈɛ ʃ t ɐ S",
    "esse": "ˈe s ɨ", "essa": "ˈɛ s ɐ", "isto": "ˈi ʃ t u", "isso": "ˈi s u",
    "aquele": "ɐ k ˈe l ɨ", "aquela": "ɐ k ˈɛ l ɐ", "aquilo": "ɐ k ˈi l u",
    "qualquer": "k w a l k ˈɛ ɾ", "quaisquer": "k w a j ʃ k ˈɛ ɾ",   # 24 Nov 2026: saía «qualquêr»
    # as contracções levam a vogal do pronome («delas» e não «dêlas», «daquela» e não «daquêla»)
    "dele": "d ˈe l ɨ", "deles": "d ˈe l ɨ S", "dela": "d ˈɛ l ɐ", "delas": "d ˈɛ l ɐ S",
    "deste": "d ˈe ʃ t ɨ", "destes": "d ˈe ʃ t ɨ S", "desta": "d ˈɛ ʃ t ɐ", "destas": "d ˈɛ ʃ t ɐ S",
    "desse": "d ˈe s ɨ", "desses": "d ˈe s ɨ S", "dessa": "d ˈɛ s ɐ", "dessas": "d ˈɛ s ɐ S",
    "daquele": "d ɐ k ˈe l ɨ", "daqueles": "d ɐ k ˈe l ɨ S", "daquela": "d ɐ k ˈɛ l ɐ", "daquelas": "d ɐ k ˈɛ l ɐ S",
    "daquilo": "d ɐ k ˈi l u", "nele": "n ˈe l ɨ", "neles": "n ˈe l ɨ S", "nela": "n ˈɛ l ɐ",
    "nelas": "n ˈɛ l ɐ S", "neste": "n ˈe ʃ t ɨ", "nestes": "n ˈe ʃ t ɨ S", "nesta": "n ˈɛ ʃ t ɐ",
    "nestas": "n ˈɛ ʃ t ɐ S", "nesse": "n ˈe s ɨ", "nesses": "n ˈe s ɨ S", "nessa": "n ˈɛ s ɐ",
    "nessas": "n ˈɛ s ɐ S", "naquele": "n ɐ k ˈe l ɨ", "naqueles": "n ɐ k ˈe l ɨ S", "naquela": "n ɐ k ˈɛ l ɐ",
    "naquelas": "n ɐ k ˈɛ l ɐ S", "naquilo": "n ɐ k ˈi l u",
    "hoje": "ˈo ʒ ɨ", "sete": "s ˈɛ t ɨ", "nove": "n ˈɔ v ɨ", "novo": "n ˈo v u", "nova": "n ˈɔ v ɐ",
    "novos": "n ˈɔ v u S", "novas": "n ˈɔ v ɐ S", "porta": "p ˈɔ ɾ t ɐ", "pedra": "p ˈɛ d ɾ ɐ",
    "festa": "f ˈɛ ʃ t ɐ", "certo": "s ˈɛ ɾ t u", "certa": "s ˈɛ ɾ t ɐ", "terra": "t ˈɛ ʁ ɐ",
    "guerra": "ɡ ˈɛ ʁ ɐ", "velho": "v ˈɐ ʎ u", "velha": "v ˈɐ ʎ ɐ", "mesmo": "m ˈe ʒ m u",
    "mesma": "m ˈe ʒ m ɐ", "fora": "f ˈɔ ɾ ɐ", "agora": "ɐ ɡ ˈɔ ɾ ɐ", "hora": "ˈɔ ɾ ɐ",
    "horas": "ˈɔ ɾ ɐ S", "cedo": "s ˈe d u", "perto": "p ˈɛ ɾ t u", "pé": "p ˈɛ", "café": "k ɐ f ˈɛ",
    "sexta": "s ˈɐ j ʃ t ɐ", "seis": "s ˈɐ j S", "dez": "d ˈɛ S", "três": "t ɾ ˈe S",
    "dois": "d ˈo j S", "doze": "d ˈo z ɨ", "treze": "t ɾ ˈe z ɨ", "dezasseis": "d ɨ z ɐ s ˈɐ j S",
    "táxi": "t ˈa k s i", "fixo": "f ˈi k s u", "fixa": "f ˈi k s ɐ", "sexo": "s ˈɛ k s u",
    "complexo": "k õ p l ˈɛ k s u", "reflexo": "ʁ ɨ f l ˈɛ k s u", "fluxo": "f l ˈu k s u",
    "tóxico": "t ˈɔ k s i k u", "próximo": "p ɾ ˈɔ s i m u", "próxima": "p ɾ ˈɔ s i m ɐ",
    "máximo": "m ˈa s i m u", "auxílio": "a w s ˈi l j u", "trouxe": "t ɾ ˈo s ɨ",
    "exame": "i z ˈɐ m ɨ", "exemplo": "i z ˈẽ p l u", "existe": "i z ˈi ʃ t ɨ",
    "existir": "i z i ʃ t ˈi ɾ", "êxito": "ˈɐ j z i t u", "exacto": "i z ˈa t u", "exacta": "i z ˈa t ɐ",
    "nunca": "n ˈũ k ɐ", "bom": "b ˈõ", "boa": "b ˈo ɐ", "boas": "b ˈo ɐ S", "bons": "b ˈõ S",
    "rio": "ʁ ˈi u", "dia": "d ˈi ɐ", "dias": "d ˈi ɐ S", "tia": "t ˈi ɐ", "tio": "t ˈi u",
    "rua": "ʁ ˈu ɐ", "lua": "l ˈu ɐ", "sua": "s ˈu ɐ", "suas": "s ˈu ɐ S", "tua": "t ˈu ɐ",
    "voo": "v ˈo u", "coelho": "k u ˈɐ ʎ u", "olho": "ˈo ʎ u", "olhos": "ˈɔ ʎ u S",
    "obra": "ˈɔ b ɾ ɐ", "onde": "ˈõ d ɨ", "homem": "ˈɔ m ɐ̃ j", "homens": "ˈɔ m ɐ̃ j S",
    "mulher": "m u ʎ ˈɛ ɾ", "flor": "f l ˈo ɾ", "flores": "f l ˈo ɾ ɨ S", "melhor": "m ɨ ʎ ˈɔ ɾ",
    "pior": "p j ˈɔ ɾ", "maior": "m ɐ j ˈɔ ɾ", "menor": "m ɨ n ˈɔ ɾ", "sol": "s ˈɔ l",
    "avó": "ɐ v ˈɔ", "avô": "ɐ v ˈo", "só": "s ˈɔ", "nós": "n ˈɔ S", "vós": "v ˈɔ S",
    "sobre": "s ˈo b ɾ ɨ", "depois": "d ɨ p ˈo j S", "também": "t ɐ̃ b ˈɐ̃ j",
    "porque": "p u ɾ k ˈe", "porquê": "p u ɾ k ˈe", "quando": "k w ˈɐ̃ d u",
    # 0.4.2 (28 Nov 2026): «amanhã» com o a inicial aberto, /a.mɐˈɲɐ̃/ (Wiktionary, Portugal); as regras davam ɐmɐɲˈɐ̃
    "amanhã": "a m ɐ ɲ ˈɐ̃",
    # 0.4.6 (1 Dez 2026): «padeiro» e «padaria» com o a pretónico aberto, «pàdeiro» e «pàdaria» (da crase de «paadeiro»);
    # o Rui, nativo: «Diz padeiro em vez de pádeiro». As regras davam pɐdˈɐjɾu e pɐdɐɾˈiɐ
    "padeiro": "p a d ˈɐ j ɾ u", "padeira": "p a d ˈɐ j ɾ ɐ", "padeiros": "p a d ˈɐ j ɾ u S", "padeiras": "p a d ˈɐ j ɾ ɐ S",
    "padaria": "p a d ɐ ɾ ˈi ɐ", "padarias": "p a d ɐ ɾ ˈi ɐ S",
    # 0.4.1 (28 Nov 2026), da 0.5.0: os números que guardam a vogal da base («novecentos» saía «nuvecentos»; o professor diz
    # «nóvecentos»). Nos compostos de «sete», «nove», «quatro» e «oito» a vogal pretónica não se reduz, porque leva o
    # acento secundário da base: Priberam «setecentos» |sè| e «dezassete» |ét|; Wiktionary pt-PT /ˌnɔ.vɨˈsẽ.tuʃ/,
    # /ˌsɛ.tɨˈsẽ.tuʃ/, /ˌkwa.tɾuˈsẽ.tuʃ/, /ˌoj.tuˈsẽ.tuʃ/, /ojˈtẽ.tɐ/, «dezanóve». Ficam reduzidas, como dizem as
    # mesmas fontes, «setenta» /sɨˈtẽ.tɐ/, «noventa» /nuˈvẽ.tɐ/, «sessenta» /sɨˈsẽ.tɐ/ e «trezentos» /tɾɨˈzẽ.tuʃ/.
    "novecentos": "n ɔ v ɨ s ˈẽ t u S", "novecentas": "n ɔ v ɨ s ˈẽ t ɐ S",
    "setecentos": "s ɛ t ɨ s ˈẽ t u S", "setecentas": "s ɛ t ɨ s ˈẽ t ɐ S",
    "quatrocentos": "k w a t ɾ u s ˈẽ t u S", "quatrocentas": "k w a t ɾ u s ˈẽ t ɐ S",
    "oitocentos": "o j t u s ˈẽ t u S", "oitocentas": "o j t u s ˈẽ t ɐ S", "oitenta": "o j t ˈẽ t ɐ",
    "dezassete": "d ɨ z ɐ s ˈɛ t ɨ", "dezanove": "d ɨ z ɐ n ˈɔ v ɨ",
}

# Antes do Acordo, o c e o p antes de ç, c e t calavam-se quase sempre («acção»,
# «óptimo»); nestas palavras ouvem-se, e escrevem-se igual depois do Acordo.
_PRONUNCIADAS = re.compile(r"^(?:facto|pacto|compact|contact|intact|tact|impact|ficç|convicç|fricç|"
                           r"egípc|rapt|apt|inapt|adept|erupç|núpc|opç|opcion|eucalipt|cépt|"
                           r"conceptu|ruptur|corrupt|abrupt|bact|caract|dicç|seccion)")

_PASTA = __import__("os").path.dirname(__file__)


def _linhas(nome):
    return [l.rstrip("\n") for l in open(__import__("os").path.join(_PASTA, nome), encoding="utf-8")
            if l.strip() and not l.startswith("#")]


# As formas em que a consoante se diz em Portugal («secção» é sɛkˈsɐ̃w, o c ouve-se), tiradas do
# dicionário AO do Natura, que só guardou o c e o p que se pronunciam: ver ferramentas/pronunciadas.py. A lista
# _PRONUNCIADAS fica para as palavras que o dicionário não tem, e para as duplas facultativas («sector», «contacto»).
PRONUNCIADAS = set(_linhas("pronunciadas.txt"))
# As grafias brasileiras que tiram a consoante que Portugal diz: «seção» lê-se «secção» (br-pt.tsv).
_BR_PT = dict(l.split("\t")[:2] for l in _linhas("br-pt.tsv"))
# As palavras em que o u de «qu»/«gu» antes de e ou i se diz em Portugal, com o trema de antes de 1945 («seqüela»,
# «freqüente», «cinqüenta», «agüentar», «bilingüe»), feitas por ferramentas/trema.py («sequela» saía
# «sekela»). As de «questão», «quente», «guerra», «aqui» ficam com o u calado, como sempre.
_TREMA = dict(l.split("\t")[:2] for l in _linhas("trema.tsv"))


def _diz_consoante(p):
    """Se o c/p antes de c, ç, t da palavra se diz: pela lista do dicionário AO; calado se a palavra é a forma
    pré-AO de um par estrito do ao90.tsv («factor», «factura»); senão, pela lista à mão."""
    if p in PRONUNCIADAS:
        return True
    if p in _CALADAS:
        return False
    return bool(_PRONUNCIADAS.match(p))


def _mudas(p, forcar=False):
    if not forcar and _diz_consoante(p):
        # a consoante diz-se, e o e e o o antes dela ficam abertos, como em sílaba fechada: «secção» sɛkˈsɐ̃ʊ̃,
        # «opção» ɔpˈsɐ̃ʊ̃, «adepto» ɐˈdɛptu, «hectare» ɛkˈtaɾɨ (o a fica como estava: «característica» ɐk)
        return re.sub(r"[eo](?=[cp][cçt])", lambda m: m[0].upper(), p)
    # e abre a vogal antes dela: «director» diɾɛˈtoɾ, «acção» aˈsɐ̃ʊ̃ (marca: maiúscula)
    return re.sub(r"([aeo])[cp](?=[cçt])", lambda m: m[1].upper(), re.sub(r"(?<=[iuáéíóúâêô])[cp](?=[cçt])", "", p))


def _unidades(p):
    """A palavra em unidades: vogais (base, acento) e consoantes (dígrafos juntos)."""
    u, i = [], 0
    while i < len(p):
        c, d = p[i], p[i:i+2]
        if d in ("ch", "lh", "nh", "rr", "ss"):
            u.append(("C", d)); i += 2; continue
        if d in ("qu", "gu", "qü", "gü") and i + 2 < len(p):
            seguinte = _ACENTOS.get(p[i+2], (p[i+2], None))[0]
            if seguinte in "ei" and d[1] == "u":
                u.append(("C", "k" if c == "q" else "ɡ")); i += 2; continue
            if seguinte in "aoei":
                u.append(("C", "k" if c == "q" else "ɡ")); u.append(("C", "w")); i += 2; continue
        if c in "AEO":
            u.append(("V", c.lower(), "aberta")); i += 1; continue
        if c in _VOGAL_LETRA or c in _ACENTOS:
            base, acento = _ACENTOS.get(c, (c, None))
            u.append(("V", base, acento)); i += 1; continue
        if c == "h":
            i += 1; continue
        u.append(("C", c)); i += 1
    return u


def _nucleos(u):
    """Os índices das vogais que são núcleo de sílaba; as outras são semivogais."""
    nuc = []
    for k, x in enumerate(u):
        if x[0] != "V":
            continue
        ant = u[k-1] if k else None
        if ant and ant[0] == "V" and x[2] in (None, "¨"):
            # ão, ãe, õe: a segunda é semivogal
            if ant[2] == "~" and x[1] in "oe":
                continue
            if x[1] in "iu":
                seg = u[k+1:k+3]
                hiato = seg and (seg[0] == ("C", "nh") or (seg[0][0] == "C" and seg[0][1] in "lmnrz"
                                 and (len(seg) == 1 or seg[1][0] == "C")))
                if not hiato:
                    continue
        nuc.append(k)
    return nuc


def _tonica(p, u, nuc):
    if not nuc:
        return None
    for k in nuc:
        if u[k][2] in ("´", "^"):
            return k
    for k in reversed(nuc):
        if u[k][2] == "~":
            return k
    if len(nuc) == 1:
        return nuc[0]
    if re.search(r"(?:[aeoAEO]s?|am|em|ens)$", p):
        return nuc[-2]
    return nuc[-1]


# As abertas medidas no áudio (0.2.0): a tónica e/o destas palavras é ɛ/ɔ, não e/o.
ABERTAS = {l.strip() for l in open(__import__("os").path.join(__import__("os").path.dirname(__file__), "abertas.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")}


# O mapa AO 1990 → pré-AO das consoantes mudas (0.4.0), flexões incluídas, feito por
# ferramentas/natura_ao.py. Só entram pares em que a forma AO não é palavra pré-AO, para que
# «fato», «pato», «rato», «retrato» nunca virem «facto», «pacto», «rapto», «retracto».
_AO = {}
_CALADAS = set()                    # as formas pré-AO dos pares estritos: a consoante cala-se («factor», «factura»)
for _c in (_l.split("\t") for _l in _linhas("ao90.tsv")):
    _AO[_c[0]] = _c[1]
    if _c[2] == "estrito":
        _CALADAS.add(_c[1])
# e os acentos que o Acordo tirou e mudam a leitura («flavonoides» saía com o o fechado):
# «heroico» → «heróico», «joia» → «jóia», «leem» → «lêem» (ao90-acentos.tsv, do mesmo natura_ao.py). Os homógrafos
# que só o contexto separa («para»/«pára», «pelo»/«pêlo») não entram: ver ao90-acentos-colisoes.tsv.
for _c in (_l.split("\t") for _l in _linhas("ao90-acentos.tsv")):
    _AO.setdefault(_c[0], _c[1])
# As graves em «-oide» e «-oico» que o dicionário não tem («flavonoides», «carotenoides», «alcaloides»): o ditongo é
# sempre o ói aberto do sufixo grego, que antes do Acordo levava acento.
_OIDE = re.compile(r"oi(?=(?:de|co|ca)s?$)")


def _pre_ao(p):
    """A palavra na grafia de antes do Acordo, se o Acordo lhe tirou uma consoante muda («fatura» → «factura»).
    Nas duplas que o Acordo deixou, quem escreve sem a consoante não a diz: «caraterística» lê-se como
    «característica» com a muda calada (a do _PRONUNCIADAS soaria), e a vogal abre na mesma. As grafias
    brasileiras sem uma consoante que Portugal diz voltam à portuguesa: «seção» → «secção»."""
    if p in _BR_PT:
        return _BR_PT[p]
    q = _AO.get(p)
    if q is None:
        return _OIDE.sub("ói", p) if not re.search(r"[áéíóúâêô]", p) else p
    return _mudas(q, forcar=True) if _diz_consoante(q) else q


def _palavra(p):
    p = _pre_ao(p)
    fora = _palavra_regras(p)
    # o «-el» final tónico é aberto: papel, pastel, quartel, Manuel, Isabel, Penafiel (23 Nov 2026, os nomes da v3)
    if p.endswith("el") and len(fora) >= 2 and fora[-1][0] == "l" and fora[-2] == ("e", 1):
        fora = fora[:-2] + [("ɛ", 1), ("l", 0)]
    if p in ABERTAS:
        fora = [({"e": "ɛ", "o": "ɔ"}.get(f, f), a) if a else (f, a) for f, a in fora]
    return fora


def _palavra_regras(p):
    """Uma palavra em fonemas: lista de (fonema, acento), com «S» para a sibilante
    final, que depende da palavra seguinte."""
    if p in EXCECOES:
        fora = []
        for f in EXCECOES[p].split():
            fora.append((f[1:], 1) if f.startswith("ˈ") else (f, 0))
        return fora
    # o u de «qu»/«gu» que se diz antes de e ou i («sequela», «frequente», «pinguim», «bilingue»): com trema, que
    # _unidades lê como [kw]/[ɡw] (trema.tsv)
    p = _mudas(_TREMA.get(p, p))
    u = _unidades(p)
    nuc = _nucleos(u)
    ton = _tonica(p, u, nuc)
    fora, salta, n = [], set(), len(u)

    def vogal_seg(k):
        return k + 1 < n and u[k+1][0] == "V"

    for k, x in enumerate(u):
        if k in salta:
            continue
        ant = u[k-1] if k else None
        seg = u[k+1] if k + 1 < n else None
        seg2 = u[k+2] if k + 2 < n else None
        fim = k == n - 1
        if x[0] == "V":
            base, acento = x[1], x[2]
            tonica = k == ton
            if k not in nuc:
                # semivogal: ou → o; ão → ɐ̃ʊ̃ (tratado na vogal); ei → ɐj (tratado na vogal)
                if base == "u" and ant and ant[1] == "o" and ant[2] in (None, "^"):
                    continue
                fora.append(("j" if base in "ie" else "w", 0))
                continue
            # nasal: til, ou m/n antes de consoante ou no fim
            nasal_mn = seg and seg[0] == "C" and seg[1] in ("m", "n") and (seg2 is None or seg2[0] == "C")
            if nasal_mn:
                salta.add(k + 1)
            nasal = acento == "~" or nasal_mn
            # -em, -ens, -ém no fim: ɐ̃j
            if base == "e" and nasal_mn and (seg2 is None or (seg2 == ("C", "s") and k + 3 == n)):
                fora += [("ɐ̃", int(tonica)), ("j", 0)]
                continue
            # -am átono no fim: ɐ̃ʊ̃ (falam)
            if base == "a" and nasal_mn and seg2 is None and not tonica:
                fora.append(("ɐ̃ʊ̃", 0)); continue
            if base == "a" and acento == "~" and seg and seg[0] == "V" and seg[1] == "o":
                fora.append(("ɐ̃ʊ̃", int(tonica))); salta.add(k + 1); continue
            if nasal:
                fora.append(({"a": "ɐ̃", "e": "ẽ", "i": "ĩ", "o": "õ", "u": "ũ"}[base], int(tonica)))
                if acento == "~" and seg and seg[0] == "V" and seg[1] == "e":
                    fora.append(("j", 0)); salta.add(k + 1)
                continue
            # e antes de x e consoante: ɐjʃ («extra», «texto»)
            if base == "e" and seg == ("C", "x") and seg2 and seg2[0] == "C" and acento is None:
                fora += [("ɐ", int(tonica)), ("j", 0), ("ʃ", 0)]; salta.add(k + 1); continue
            # ditongo ei: ɐj (é: ɛj)
            if base == "e" and seg and seg[0] == "V" and seg[1] == "i" and (k + 1) not in nuc:
                fora.append(("ɛ" if acento == "´" else "ɐ", int(tonica))); continue
            if tonica:
                if base == "a":
                    v = "a" if acento == "´" else "ɐ" if acento == "^" else (
                        "ɐ" if seg and seg[0] == "C" and seg[1] in ("m", "n", "nh") and seg2 and seg2[0] == "V" else "a")
                elif base == "e":
                    v = "ɛ" if acento in ("´", "aberta") else "e" if acento == "^" else (
                        "ɐ" if seg and seg[0] == "C" and seg[1] in ("lh", "nh", "ch", "j") else "e")
                elif base == "o":
                    v = "ɔ" if acento in ("´", "aberta") else "o"
                else:
                    v = base
                fora.append((v, 1)); continue
            # átona
            if base == "o" and seg and seg[0] == "V" and seg[1] == "u" and (k + 1) not in nuc:
                fora.append(("o", 0)); continue
            if base in "eiou" and vogal_seg(k) and (k + 1) in nuc and acento is None:
                fora.append(("j" if base in "ei" else "w", 0)); continue
            if acento in ("`", "aberta"):
                fora.append(({"a": "a", "e": "ɛ", "o": "ɔ"}[base], 0)); continue
            if base == "e" and k == 0 and seg and seg == ("C", "x"):
                if seg2 and seg2[0] == "V":
                    fora += [("i", 0), ("z", 0)]
                else:
                    fora += [("ɐ", 0), ("j", 0), ("ʃ", 0)]
                salta.add(k + 1); continue
            fora.append(({"a": "ɐ", "e": "ɨ", "i": "i", "o": "u", "u": "u"}[base], 0)); continue
        # consoantes
        c = x[1]
        prox_v = seg and seg[0] == "V"
        frente = prox_v and seg[1] in "ei"
        if c in ("s", "z"):
            if c == "s" and k == 0:
                fora.append(("s", 0))
            elif prox_v and ant and (ant[0] == "V"):
                fora.append(("z", 0))
            elif prox_v:
                fora.append(("s" if c == "s" else "z", 0))
            elif fim:
                fora.append(("S", 0))
            else:
                fora.append(("ʒ" if _primeiro_som(u[k+1]) in _VOZEADAS else "ʃ", 0))
            continue
        if c == "x":
            if fim:
                fora += [("k", 0), ("s", 0)]
            else:
                fora.append(("ʃ", 0))
            continue
        if c == "r":
            fora.append(("ʁ" if k == 0 or (ant and ant[0] == "C" and ant[1] in ("n", "l", "s")) else "ɾ", 0))
            continue
        mapa = {"c": "s" if frente else "k", "g": "ʒ" if frente else "ɡ", "ç": "s", "ch": "ʃ", "lh": "ʎ",
                "nh": "ɲ", "rr": "ʁ", "ss": "s", "j": "ʒ", "q": "k", "k": "k", "w": "w", "ɡ": "ɡ"}
        fora.append((mapa.get(c, c), 0))
    return fora


def _primeiro_som(x):
    if x[0] == "V":
        return "a"
    return {"c": "k", "g": "ɡ", "ç": "s", "ch": "ʃ", "lh": "ʎ", "nh": "ɲ", "rr": "ʁ", "ss": "s",
            "j": "ʒ", "q": "k", "r": "ɾ"}.get(x[1], x[1])


# Os homógrafos que só o contexto separa (o modelo dizia «séde» na sede de beber, e o professor «sêde» nas duas). Cada regra olha para a palavra de antes e as duas de depois; na dúvida fica a vogal fechada, que é a das
# regras. «sede»: fechada a de beber («tenho sede», «com sede», «morrer de sede», «matar a sede»), aberta a de uma
# instituição («na sede», «à sede», «a sede da junta», «sede social», «sede de concelho»). «seca»: fechada o nome e o
# adjectivo («a seca», «terra seca», «que seca!»), aberta o verbo secar («se seca», «ele seca», «seca ao sol»). «molho»: fechado o da
# cozinha («molho de tomate»), aberto o feixe («um molho de lenha»), o verbo molhar («eu molho») e o «de molho».
_TER = set("""ter tenho tens tem temos tendes têm tinha tinhas tínhamos tinham tive tiveste teve tivemos tiveram tenha
tenhas tenhamos tenham tiver tiveres tivermos tiverem terá terás teremos terão terei teria terias teríamos teriam tendo
tido""".split())
_MATAR = set("matar mata matas matamos matam matava matavam matou matei mataram mate matem".split())
_SEDE_ABRE_DEPOIS = set("""da do das dos social nacional central regional distrital episcopal oficial própria principal
europeia administrativa actual atual nova antiga""".split())
_SEDE_FORTE = set("social nacional central regional distrital episcopal oficial administrativa principal europeia".split())
_SEDE_ABRE_ANTES = set("na à pela nova antiga cuja numa".split())
_SEDE_INSTITUICAO = set("""concelho distrito freguesia governo campanha empresa associação junta câmara partido clube
banco diocese bispado comarca sociedade cooperativa sindicato ordem misericórdia companhia federação""".split())
_SECA_VERBO_ANTES = set("se ele ela você isto isso aquilo não já também nunca sempre ainda tudo quem".split())
_SECA_VERBO_DEPOIS = set("ao à aos às depressa rapidamente devagar logo num numa sozinha sozinho".split())
_SECA_NOME_ANTES = set("a uma grande esta essa aquela da na pela numa outra nova".split())
_COZINHA = set("""tomate manteiga soja caril carne vinho natas mostarda cebola alho escabeche peixe cogumelos pimenta
iogurte queijo limão laranja mel vinagre azeite""".split())
# 0.4.5 (30 Nov 2026): o «molho de X» é o de comer quando X entra num molho (o que se cozinha), e o feixe quando X é coisa
# que se ata em molho (chaves, lenha, ervas como a salsa e os coentros, flores, papéis): por isso só esta lista fecha, e o
# resto (o desconhecido também) fica no feixe, como até aqui
_COZINHA |= set("""amendoim amendoins gengibre pimento pimentos marisco camarão camarões ostra ostras cerveja leite coco caju
chocolate caramelo framboesa framboesas frutos morango morangos maracujá manga ananás ameixa ameixas cereja cerejas tamarindo
malagueta malaguetas anchova anchovas alcaparra alcaparras nata gema gemas ovo ovos açafrão cogumelo frango porco vitela
assado churrasco estufado carril curry pesto rábano wasabi""".split())
# 0.4.4: o verbo molhar nas formas de tónica aberta, e o molhe do porto: sempre «ó» (antes saíam fechados, «a chuva môlha»)
_MOLHAR = set("molha molhas molham molhe molhes molhem".split())
_MOLHO_VERBO_ANTES = set("eu me te se não".split())    # 0.4.5: sem o «nos», que é sobretudo em + os («nos molhos»)
_MOLHO_VERBO_DEPOIS = set("o a os as sempre nunca bem".split())    # no começo da frase: «Molho o pão no café.»
# 0.4.3: «colher», aberta o nome («uma colher de sopa») e fechada o
# verbo («vou colher as uvas», «estão a colher»); «gosto», «almoço» e «acordo», fechados os nomes («o gosto», «ao
# almoço», «de acordo») e abertos o verbo na 1.ª pessoa («eu gosto», «não almoço», «acordo cedo»). Na dúvida: o nome da
# colher quando há determinante antes, o verbo do gosto (é o mais frequente), e os nomes do almoço e do acordo.
_DETERMINANTE = set("""a o as os uma um umas uns da do das dos na no nas nos à ao às aos pela pelo pelas pelos numa num
duma dum esta este estas estes essa esse essas esses aquela aquele aquelas aqueles cada outra outro sua seu suas seus minha
meu minhas meus tua teu tuas teus nossa nosso vossa vosso meia meio duas dois três quatro primeira segunda última
qualquer""".split())
_A_INFINITIVO = set("""está estão estava estavam estou estamos esteve estiveram estar começa começam começou começaram
começar andam anda andava andavam continua continuam continuar voltou voltaram vai vão vamos foi foram ir ia iam
aprender aprendeu ensinar ensinou ajudar ajudou""".split())
_COLHER_DE = set("""sopa chá café sobremesa pau madeira prata plástico metal açúcar sal azeite manteiga mel farinha arroz
xarope leite iogurte""".split())
_VERBO_1P_ANTES = set("eu não já sempre nunca também só hoje quando ainda mal raramente normalmente geralmente".split())
_GOSTO_NOME_ANTES = _DETERMINANTE | _TER | set("""com sem bom mau muito pouco tanto grande tal mesmo dá dava deu dão
davam dar""".split())     # sem «mais»: «a que eu mais gosto» é o verbo
_ACORDO_VERBO_DEPOIS = set("cedo tarde às sempre todos todas muitas me".split())

# 0.4.5 (30 Nov 2026): o «o» tónico aberto que se lia fechado (apanhado pelo verificador da 2.1, confirmado no Priberam e no
# Wiktionary): as formas rizotónicas de -olher no presente (escolhes, escolhe, escolhem; a 1.ª pessoa e o conjuntivo,
# escolho e escolha, ficam fechados), as de olhar e molhar (olhas, olham, olhe; «eu olho»), e as palavras em -ola e -ole
# (mola, cola, sola, camisola; mole, gole, fole, engole), fora as que o Priberam dá fechadas: cebola, e quando são nomes o
# «controle» (|ô|; em Portugal o nome é «controlo», e «controle» só é nome no Brasil: depois de um determinante, de uma
# preposição ou de um verbo, «o controle», «sem controle», «tinha controle»; depois de um sujeito, de um pronome ou de «que»
# é o verbo, aberto: «que ele controle», «não se controle») e a rola, a ave (|ô|: «as rolas», «de rolas»; «a pedra rola»)
# 0.4.5 (30 Nov 2026): os plurais com metafonia (o «ô» do singular que abre no plural) que o Priberam dá só abertos
# («Plural: poços |pó|»), procurados nas palavras do corpus: 71 formas. Ficam como estão os que ele dá com as duas
# leituras (almoços, bolsos, contornos, esgotos, portos, tolos, topos) e os molhos, que são do contexto.
_PLURAL_ABERTO = set("""aeroportos ambiciosos ansiosos apetitosos argilosos carinhosos caroços cautelosos chuvosos compostos corvos
cremosos criminosos criteriosos cuidadosos curiosos deliciosos desportos destroços dispostos dolorosos espaçosos
estrondosos expostos famosos fornos fossos furiosos generosos grossos gulosos impostos interpostos jogos
leprosos luminosos maliciosos maravilhosos medulosos misteriosos nebulosos numerosos opostos orgulhosos ossos
paradoxos perigosos piedosos poderosos poros postos povos poços preciosos pressupostos propostos reforços
religiosos respeitosos rigorosos saudosos silenciosos sobrepostos supostos talentosos terrosos troços valiosos
vigorosos virtuosos volumosos""".split())
# 0.4.5 (30 Nov 2026): os adjectivos em -oso, regra da gramática sem excepções: o singular fecha (famoso), o plural e o
# feminino abrem (famosos, famosa, famosas). Fora os nomes que não são adjectivos e que o Priberam dá fechados (esposa,
# esposos, raposa, raposos) e dois apelidos (Barbosa, Feitosa); e só com duas letras ou mais antes do -os-, para não
# apanhar «rosa» nem «posa»
_OSO_NOMES = set("esposa esposas esposos raposa raposas raposos barbosa feitosa".split())
_OLA_FECHADA = set("cebola cebolas ampola ampolas autocontrole autocontroles boole pole nicholas".split())   # |ô| no Priberam; e
# três nomes ingleses, em que o «o» fechado fica mais perto do original
_CONTROLE = ("controle", "controles")
_VERBO_SUJEITO = set("eu tu ele ela você nós vós eles elas vocês me te se nos vos lhe lhes que não".split())
_CLITICO_O = set("o a os as lo la los las".split())
_ANTES_CLITICO = set("que não se quem já nunca também ainda".split())
_NOME_ANTES = _DETERMINANTE | _TER | set("de com sem em mais menos muito pouco bom mau tanto meio".split())
_OBJECTO = set("o os a as um uma uns umas".split())                      # «molho o pão», «olho a rua»
_A_NAO_OBJECTO = set("mais menos gosto partir seguir".split())             # «molho a mais», «molho a gosto»
_CLITICO = ("me", "te", "se", "nos", "vos", "lhe", "lhes")                  # «molho-me», depois do hífen


def _verbo_o(orto, n, depois_verbo=()):
    """Se «molho» ou «olho» na posição n é o verbo (molhar, olhar): depois de um sujeito ou de um advérbio («eu sempre molho»),
    antes de um complemento («molho o pão», «olho para o mar») ou de um pronome enclítico; nunca depois de um determinante
    ou de uma preposição («o molho», «de molho», «no olho»)."""
    antes = orto[n - 1] if n > 0 else ""
    antes2 = orto[n - 2] if n > 1 else ""
    depois = orto[n + 1] if n + 1 < len(orto) else ""
    depois2 = orto[n + 2] if n + 2 < len(orto) else ""
    if antes in _NOME_ANTES:
        return False
    if antes in _MOLHO_VERBO_ANTES or antes2 == "eu" or depois in depois_verbo:
        return True
    if depois in _OBJECTO:
        return not (depois == "a" and (depois2 in _A_NAO_OBJECTO or depois2.endswith("r")))
    return False


def _o_aberto(orto, n):
    """0.4.5: o «o» tónico da palavra n é aberto por estas regras (e não pelo contexto dos homógrafos)."""
    w = orto[n]
    # um acento gráfico quer dizer que a tónica é outra (sêmola, pérola, tômbola): o «o» de -ola não é tónico
    if re.search(r"[áéíóúâêô]", w):
        return False
    if w in _PLURAL_ABERTO or (re.search(r"[a-zà-ü]{2}os(a|as|os)$", w) and w not in _OSO_NOMES):
        return True
    if w in _OLA_FECHADA or (w in ("rola", "rolas") and n > 0 and orto[n - 1] in _NOME_ANTES):
        return False
    if w in _CONTROLE:
        antes = orto[n - 1] if n > 0 else ""
        antes2 = orto[n - 2] if n > 1 else ""
        return antes in _VERBO_SUJEITO or (antes in _CLITICO_O and antes2 in _ANTES_CLITICO)
    # -olhe: só nos verbos com fonte (olhar, molhar e os de -olher: colher, escolher, recolher, acolher, encolher, tolher);
    # os de -olhar tirados de nomes de «o» fechado (arrolhar, aferrolhar, desfolhar, despiolhar) ficam como estavam
    if (re.search(r"ol(a|as|am|e|es|em)$", w) or re.search(r"(?:^|[ctm]|entre|sobre)olh(e|es|em)$", w)
            or w in ("olhas", "olham")):
        return True
    return w == "olho" and _verbo_o(orto, n, ("para",))


_LESTE_ANTES = set("""a de do ao no para pelo o lado vento ventos costa zona margem fronteira banda parte extremo europa
oeste norte sul nordeste sudeste""".split())


def _leste_cardeal(orto, n):
    """«leste» é o ponto cardeal (aberto: «vem de leste», «do lado leste», «o vento leste», «leste do rio»), ou o verbo
    ler (fechado: «já leste o livro»)."""
    antes = orto[n - 1] if n > 0 else ""
    depois = orto[n + 1] if n + 1 < len(orto) else ""
    return antes in _LESTE_ANTES or depois in ("do", "da", "dos", "das", "europeu", "europeia")


def _homografo(orto, n):
    """'aberta', 'fechada' ou None (a palavra n não é um destes homógrafos)."""
    w = orto[n]
    antes = orto[n - 1] if n > 0 else ""
    antes2 = orto[n - 2] if n > 1 else ""
    depois = orto[n + 1] if n + 1 < len(orto) else ""
    depois2 = orto[n + 2] if n + 2 < len(orto) else ""
    if w in ("sede", "sedes"):
        if depois in _SEDE_FORTE:                   # «tem sede social»: a instituição, mesmo depois de «ter»
            return "aberta"
        if antes in _TER or antes in ("com", "de", "muita", "pouca", "tanta") or (antes == "a" and antes2 in _MATAR):
            return "fechada"
        if depois in _SEDE_ABRE_DEPOIS or antes in _SEDE_ABRE_ANTES or (depois == "de" and depois2 in _SEDE_INSTITUICAO):
            return "aberta"
        return "fechada"
    if w == "seca":
        if antes in _SECA_NOME_ANTES:
            return "fechada"
        # o verbo: com sujeito ou advérbio antes, ou com complemento depois («o vento seca a terra», «seca ao sol»)
        if (antes in _SECA_VERBO_ANTES or depois in _SECA_VERBO_DEPOIS or (antes == "que" and n > 1 and depois)
                or depois in ("o", "os", "a", "as", "tudo", "bem", "mal")):
            return "aberta"
        return "fechada"
    if w in ("colher", "colheres"):
        if antes == "a" and antes2 in _A_INFINITIVO:          # «estão a colher as uvas»
            return "fechada"
        if w == "colheres" and antes not in ("se", "quando"):  # o plural é o nome, salvo «se colheres»
            return "aberta"
        if antes in _DETERMINANTE or antes in ("com", "sem") or (depois == "de" and depois2 in _COLHER_DE):
            return "aberta"
        return "fechada"
    if w == "gosto":
        return "fechada" if antes in _GOSTO_NOME_ANTES else "aberta"
    if w in ("almoço", "acordo"):
        if antes in _VERBO_1P_ANTES or (w == "acordo" and depois in _ACORDO_VERBO_DEPOIS):
            return "aberta"
        return "fechada"
    if w in _MOLHAR:
        return "aberta"
    if w in ("molho", "molhos"):
        # o verbo molhar («eu molho», «Molho o pão», 0.4.5: «eu sempre molho o pão»); o «de molho» (pôr, deixar, ficar, estar ou
        # ter de molho) é o molho de comer, fechado, como no Priberam e no Wiktionary (0.4.5, a pedido do Rui, 30 Nov 2026)
        if w == "molho" and (_verbo_o(orto, n, _CLITICO) or (n == 0 and depois in _MOLHO_VERBO_DEPOIS)):
            return "aberta"
        # 0.4.6 (1 Dez 2026): o «de molho» é sempre o de pôr de molho, mesmo seguido de «de» («pôr o bacalhau de molho de
        # véspera»), que antes caía no feixe («molho de X»); o Rui: «É de môlho!»
        if antes == "de":
            return "fechada"
        if depois == "de" and depois2 not in _COZINHA:
            return "aberta"
        return "fechada"
    if _o_aberto(orto, n):
        return "aberta"
    return None


def _ortografia(texto):
    """As palavras do texto (já normalizado), em minúsculas e pela ordem das peças."""
    return [w for parte in re.split(r"([,.?!;:\"\x27()—…])", texto) if parte.strip() and parte not in PONTUACAO
            for w in [re.sub(r"[^a-zà-üç]", "", x) for x in re.split(r"[\s\-]+", parte.lower()) if re.search(r"[a-zà-ü]", x)]]


def ajuda(texto):
    """O texto como se dá a ler a outro sintetizador (o professor dos dados): os números por extenso e uma grafia de
    ajuda nos homógrafos («lêste» do verbo ler, «sêde»/«séde», «sêca»/«séca», «mólho» do feixe, «moulho» da cozinha),
    decididos pelas mesmas regras que os fonemas. O «molho» da cozinha escreve-se «moulho» (0.4.4, 30 Nov 2026): o Qwen diz
    «mólho» com «molho» e com «môlho» (1 e 5 leituras fechadas em 36), e o «ou» de Lisboa fecha-o (32 em 36, sem ditongo)."""
    texto = _normalizar(texto)
    orto = _ortografia(texto)
    marcas = {}
    for n, w in enumerate(orto):
        if w == "leste" and not _leste_cardeal(orto, n):
            marcas[n] = "lêste"
        h = _homografo(orto, n)
        if h and w.startswith("sede"):
            marcas[n] = ("séde" if h == "aberta" else "sêde") + w[4:]
        elif h and w == "seca":
            marcas[n] = "séca" if h == "aberta" else "sêca"
        elif h == "aberta" and w.startswith("molho"):
            marcas[n] = "mólho" + w[5:]
        elif h == "fechada" and w.startswith("molho"):
            marcas[n] = "moulho" + w[5:]
    contador = iter(range(10**9))
    def troca(m):
        n = next(contador); nova = marcas.get(n)
        if nova is None: return m[0]
        return nova[0].upper() + nova[1:] if m[0][0].isupper() else nova
    # as mesmas palavras e pela mesma ordem que _ortografia: letras, partidas por espaço, hífen e pontuação
    return re.sub(r"[A-Za-zÀ-ÿ]+(?:[^\sA-Za-zÀ-ÿ\-,.?!;:\"\x27()—…]+[A-Za-zÀ-ÿ]+)*", troca, texto)


def _normalizar(texto):
    texto = unicodedata.normalize("NFC", texto)
    texto = texto.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "«": '"', "»": '"',
                                           "–": "—", "―": "—", "[": "(", "]": ")"}))
    texto = re.sub(r"\.{3,}", "…", texto)
    texto = por_extenso(texto)
    return re.sub(r"\s+", " ", texto).strip()


def pecas(texto):
    """O texto em peças, como o front end do tiny-voca as pede: (True, pontuação) ou
    (False, [palavra, ...]), cada palavra uma lista de (fonema, acento 0/1)."""
    pedacos = []
    for parte in re.split(r"([,.?!;:\"'()—…])", _normalizar(texto)):
        if not parte.strip():
            continue
        if parte in PONTUACAO:
            pedacos.append((True, parte)); continue
        palavras = [w for w in re.split(r"[\s\-]+", parte.lower()) if re.search(r"[a-zà-ü]", w)]
        pedacos.append((False, [_palavra(re.sub(r"[^a-zà-üç]", "", w)) for w in palavras]))
    # «leste»: o verbo («já leste») é fechado; o ponto cardeal (_leste_cardeal: «de leste», «do lado leste»,
    # «leste do rio») é aberto (20 Nov 2026: o modelo dizia «já léste» em vez de «já lêste»)
    _orto = [w for parte in re.split(r"([,.?!;:\"\x27()—…])", _normalizar(texto)) if parte.strip() and parte not in PONTUACAO
             for w in [re.sub(r"[^a-zà-üç]", "", x) for x in re.split(r"[\s\-]+", parte.lower()) if re.search(r"[a-zà-ü]", x)]]
    _seq = [(i, j) for i, (pont, v) in enumerate(pedacos) if not pont for j in range(len(v))]
    for n, (i, j) in enumerate(_seq):
        if n < len(_orto) and _orto[n] == "leste" and _leste_cardeal(_orto, n):
            pedacos[i][1][j] = [("ɛ", a) if (f == "e" and a) else (f, a) for f, a in pedacos[i][1][j]]
    # os homógrafos de contexto: a tónica abre quando a regra o pede
    for n, (i, j) in enumerate(_seq):
        if n < len(_orto) and _homografo(_orto, n) == "aberta":
            pedacos[i][1][j] = [({"e": "ɛ", "o": "ɔ"}.get(f, f), a) if a else (f, a) for f, a in pedacos[i][1][j]]
    # a sibilante final: z antes de vogal, ʒ antes de consoante vozeada, ʃ no resto
    sequencia = [(i, j) for i, (pont, v) in enumerate(pedacos) if not pont for j in range(len(v))]
    for n, (i, j) in enumerate(sequencia):
        palavra = pedacos[i][1][j]
        if not palavra or palavra[-1][0] != "S":
            continue
        seguinte = None
        if n + 1 < len(sequencia) and sequencia[n+1][0] == i:
            seguinte = pedacos[i][1][sequencia[n+1][1]][0][0] if pedacos[i][1][sequencia[n+1][1]] else None
        if seguinte is None:
            som = "ʃ"
        elif seguinte in VOGAIS or seguinte in ("j", "w"):
            som = "z"
        else:
            som = "ʒ" if seguinte in _VOZEADAS else "ʃ"
        palavra[-1] = (som, 0)
    return pedacos


def fonemas(texto):
    """O texto em fonemas, legível: palavras separadas por espaço, a tónica com ˈ."""
    fora = []
    for pont, v in pecas(texto):
        if pont:
            fora.append(v); continue
        for palavra in v:
            fora.append("".join(("ˈ" if a else "") + f for f, a in palavra))
    return " ".join(fora)
