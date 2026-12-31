"""Emoji and symbol names from Unicode CLDR: assets/emoji/<lang>.tsv (the emoji of ru.tsv, in its order) and
assets/symbols/<lang>.tsv (the symbols of en.tsv with their levels, then marks of the language's own).
Usage: make_names.py lang [lang ...]. A name CLDR lacks in the language is left out."""
import json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import spoken_symbols

ASSETS = Path(__file__).parents[1] / "app/src/main/assets"
CLDR = "https://raw.githubusercontent.com/unicode-org/cldr-json/48.0.0/cldr-json/"
OWN = {  # marks CLDR does not name
    "zh": "。 句号|， 逗号|、 顿号|！ 感叹号|？ 问号|； 分号|： 冒号|「 左引号|」 右引号|《 左书名号|》 右书名号|（ 左括号|） 右括号",
    "ja": "。 くてん|、 とうてん|！ びっくりマーク|？ はてなマーク|「 かぎかっこ|」 かぎかっことじる|『 にじゅうかぎかっこ|』 にじゅうかぎかっことじる|・ なかぐろ|（ かっこ|） かっことじる|： コロン",
    "hi": "। पूर्ण विराम|॥ दोहरा दंड", "ur": "۔ ختمہ", "bn": "। দাঁড়ি|॥ দুই দাঁড়ি", "sa": "। दण्डः|॥ द्विदण्डः", "mr": "। दंड", "ne": "। पूर्णविराम|॥ दोहोरो पूर्णविराम", "pa": "। ਡੰਡੀ", "or": "। ପୂର୍ଣ୍ଣଚ୍ଛେଦ", "sd": "। पूर्ण विराम", "mni": "꯫ ꯆꯩꯈꯩ",
}

# also without a name in CLDR: the quote, the opening bracket and the number sign
BASIC = {
    "bg": ("кавички", "лява скоба", "номер"),
    "sr": ("наводници", "отворена заграда", "број"),
    "id": ("tanda kutip", "kurung buka", "pagar"),
    "ne": ("उद्धरण चिह्न", "कोष्ठक सुरु", "नम्बर"),
    "th": ("เครื่องหมายคำพูด", "วงเล็บเปิด", "หมายเลข"),
    "fi": ("lainausmerkki", "vasen sulku", "numero"),
    "be": ("двукоссе", "пачатковая дужка", "нумар"),
    "bn": ("উদ্ধৃতি চিহ্ন", "প্রথম বন্ধনী শুরু", "নম্বর"),
    "ml": ("ഉദ്ധരണ ചിഹ്നം", "ബ്രാക്കറ്റ് ആരംഭം", "നമ്പർ"),
    "sa": ("उद्धरणचिह्नम्", "कोष्ठकारम्भः", "सङ्ख्या"),
    "de": ("Anführungszeichen", "öffnende runde Klammer", "Nummer"),
    "el": ("εισαγωγικά", "αριστερή παρένθεση", "αριθμός"),
    "fa": ("علامت نقل قول", "پرانتز باز", "شماره"),
    "gu": ("અવતરણ ચિહ્ન", "શરૂ થતો કૌંસ", "નંબર"),
    "he": ("מירכאות", "סימן סוגריים פותח", "מספר"),
    "hi": ("उद्धरण चिह्न", "खुला कोष्ठक", "संख्या"),
    "it": ("virgolette", "parentesi di apertura", "numero"),
    "ja": ("引用符", "開き括弧", "ナンバー"),
    "ko": ("따옴표", "여는 괄호", "번호"),
    "pl": ("cudzysłów", "nawias otwierający", "numer"),
    "pt": ("aspas", "parêntese de abertura", "número"),
    "sw": ("alama ya kunukuu", "fungua mabano", "nambari"),
    "te": ("కొటేషన్ గుర్తు", "తెరిచిన కుండలీకరణము", "సంఖ్య"),
    "ur": ("علامت اقتباس", "کھلا قوسین", "نمبر"),
    "uz": ("qoʻshtirnoq", "ochiluvchi qavs", "raqam"),
    "vi": ("dấu ngoặc kép", "dấu ngoặc đơn mở", "số"),
    "zh": ("引号", "左括号", "编号"),
}

NEAREST = {"sa": "hi", "sd": "hi"}  # CLDR names a few signs only in Sanskrit, and has Sindhi in Arabic letters: the others in Hindi, which their voices can read
NONE = {"sd", "mni", "ckb", "ku"}  # nothing (Kurmanji: two signs) in CLDR in the letters that the voice reads: the names of spoken_symbols.py alone

def fetch(path):
    with urllib.request.urlopen(CLDR + path, timeout=60) as r:
        return json.load(r)

def names(lang):
    return {**(cldr(NEAREST[lang]) if lang in NEAREST else {}), **({} if lang in NONE else cldr(lang))}

def cldr(lang):
    whole = fetch(f"cldr-annotations-full/annotations/{lang}/annotations.json")["annotations"]["annotations"]
    derived = fetch(f"cldr-annotations-derived-full/annotationsDerived/{lang}/annotations.json")["annotationsDerived"]["annotations"]
    return {k.replace("\ufe0f", ""): v["tts"][0] for table in (derived, whole) for k, v in table.items() if v.get("tts")}

def rows(file):
    return [line.split("\t") for line in (ASSETS / file).read_text(encoding="utf-8").splitlines()]

def write(lang, table):
    table = {**dict(zip('"(№', BASIC.get(lang, ()))), **table}
    if lang not in BASIC:
        table |= spoken_symbols.spoken(lang)
    emoji = [f"{r[0]}\t{table[r[0]]}" for r in rows("emoji/ru.tsv") if r[0] in table]
    symbols = [f"{r[0]}\t{table[r[0]]}\t{r[2]}" for r in rows("symbols/en.tsv") if r[0] in table and r[0] not in "−․"]
    symbols += [f"{m.split(' ', 1)[0]}\t{m.split(' ', 1)[1]}\tall" for m in OWN.get(lang, "").split("|") if m]
    (ASSETS / f"emoji/{lang}.tsv").write_text("\n".join(emoji) + "\n", encoding="utf-8")
    (ASSETS / f"symbols/{lang}.tsv").write_text("\n".join(symbols) + "\n", encoding="utf-8")
    spoken_symbols.apply(lang)
    print(lang, len(emoji), "emoji,", len(symbols), "symbols")

with ThreadPoolExecutor(6) as pool:
    for lang, table in zip(sys.argv[1:], pool.map(names, sys.argv[1:])):
        write(lang, table)
