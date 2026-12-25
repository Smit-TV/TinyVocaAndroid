"""Uzbek Latin phoneme frontend, version 1 (Apache-2.0).
Modified for Uzbek from tiny-voca's English frontend. Rule-based baseline:
one token per phone, explicit boundaries, final-vowel stress feature. Loanword
stress and context-dependent vowel allophones remain limitations to evaluate.
Digits must be normalized upstream to the exact spoken form, as in the corpus.
"""
from dataclasses import dataclass
import hashlib,json,re,unicodedata
from pathlib import Path
FRONTEND_VERSION=102
FRONTENDS=("uzbek",)
FRONTEND_VARIABLE="TINY_VOCA_FRONTEND"
PAD,BOS,EOS,SP,UNK="<pad>","<bos>","<eos>","<sp>","<unk>"
SPECIALS=(PAD,BOS,EOS,SP,UNK)
PUNCTUATION=(",",".","?","!",";",":",'"',"'","(",")","—","…")
CONSONANTS=("p","b","t","d","k","ɡ","q","f","v","s","z","ʃ","ʒ","h","x","ɣ","m","n","ŋ","l","r","j","tʃ","dʒ","ʔ")
VOWELS=("a","e","i","ɒ","o","u")
PHONES=CONSONANTS+VOWELS
SYMBOLS=SPECIALS+PUNCTUATION+PHONES
SYMBOL_TO_ID={s:i for i,s in enumerate(SYMBOLS)}
PHONE_SET=frozenset(PHONES)
PHONE_IDS=frozenset(SYMBOL_TO_ID[s] for s in PHONES)|{SYMBOL_TO_ID[UNK]}
VOWEL_SET=frozenset(VOWELS)
VOICELESS=frozenset(("p","t","k","q","f","s","ʃ","h","x","tʃ","ʔ"))
MAP={"a":"a","b":"b","d":"d","e":"e","f":"f","g":"ɡ","h":"h","i":"i","j":"dʒ","k":"k","l":"l","m":"m","n":"n","o":"ɒ","p":"p","q":"q","r":"r","s":"s","t":"t","u":"u","v":"v","x":"x","y":"j","z":"z","sh":"ʃ","ch":"tʃ","ng":"ŋ","o'":"o","g'":"ɣ","'":"ʔ","c":"s","w":"v"}
APOSTROPHES=str.maketrans({c:"'" for c in "‘’ʻʼ`´ʹ"})
@dataclass(frozen=True)
class Phonemized:
    symbols:tuple
    ids:tuple
    stress:tuple
    unknown:tuple
    def __len__(self): return len(self.ids)
class NothingToPronounce(ValueError): pass
def frontend(): return "uzbek"
def set_frontend(name):
    if name!="uzbek": raise ValueError("This checkpoint requires the Uzbek frontend")
def frontend_identity():
    return {"frontend_version":FRONTEND_VERSION,"language":"uz","symbols":list(SYMBOLS),"map":MAP,"stress":"last vowel; baseline","loanwords":hashlib.sha256(LOAN_FILE.read_bytes()).hexdigest(),"code_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
def frontend_fingerprint(): return hashlib.sha256(json.dumps(frontend_identity(),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def frontend_runtime(): return {"phonemizer":"uzbek-rule-based-v1","code_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
# Russian-style loanwords: an "o" before the stressed syllable is said "a" (model -> madel, dostavka -> dastavka).
# The list was made from our own training texts; Uzbek endings stay attached (modeliman -> madeliman).
LOAN_FILE=Path(__file__).with_name("loan_o.json")
LOAN_O=json.loads(LOAN_FILE.read_text(encoding="utf-8"))["words"]
def respell(word):
    if word in LOAN_O: return LOAN_O[word]
    for cut in range(len(word)-1,3,-1):
        if len(word)-cut<=6 and word[:cut] in LOAN_O: return LOAN_O[word[:cut]]+word[cut:]
    return word
def normalize_text(text):
    text=unicodedata.normalize("NFKC",text).translate(APOSTROPHES).lower()
    text=text.translate(str.maketrans({"–":"—","«":'"',"»":'"',"“":'"',"”":'"'}))
    return re.sub(r"\s+"," ",text).strip()
def phonemize(text):
    if not isinstance(text,str) or not text.strip(): raise ValueError("text must not be empty")
    text=normalize_text(text)
    if re.search(r"\d",text): raise ValueError("Normalize digits to Uzbek spoken words before phonemization")
    pieces=re.findall(r"[a-z]+(?:'[a-z]*)*|[^\w\s]",text)
    symbols=[BOS];stress=[0];unknown=[]
    for piece in pieces:
        if piece in PUNCTUATION:
            if symbols[-1]!=piece: symbols.append(piece);stress.append(0)
            continue
        if piece=="-":
            if symbols[-1] in PHONE_SET: symbols.append(SP);stress.append(0)
            continue
        if not re.fullmatch(r"[a-z]+(?:'[a-z]*)*",piece):
            unknown.append(piece);symbols.append(UNK);stress.append(0);continue
        if symbols[-1] in PHONE_SET: symbols.append(SP);stress.append(0)
        piece=respell(piece)
        phones=[];i=0
        while i<len(piece):
            unit=piece[i:i+2] if piece[i:i+2] in MAP else piece[i]
            if unit not in MAP: unknown.append(unit)
            phones.append(MAP.get(unit,UNK));i+=len(unit)
        last=next((i for i in range(len(phones)-1,-1,-1) if phones[i] in VOWEL_SET),-1)
        symbols.extend(phones);stress.extend(1 if i==last else 0 for i in range(len(phones)))
    # Do not silently drop Cyrillic or unsupported letters.
    if re.search(r"[^a-z\W\d_]",text): unknown.append("unsupported alphabet")
    if not any(s in PHONE_SET for s in symbols): raise NothingToPronounce("No Uzbek Latin words to pronounce")
    symbols.append(EOS);stress.append(0)
    return Phonemized(tuple(symbols),tuple(SYMBOL_TO_ID[s] for s in symbols),tuple(stress),tuple(unknown))
def is_phone(ids): return [int(i) in PHONE_IDS for i in ids]
