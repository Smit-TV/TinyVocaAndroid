"""Tiny Voca Fast for Android: the voice of chibi-zh (vorojar). Its own reader is JavaScript with a short word list; here the text is read as for
the voice of chibi-cn-tts (../zh_yq: numbers, signs, words, tones), and the sounds are written with this model's symbols."""
import hashlib
import json
from types import SimpleNamespace

from tvf import frontends

_FINALS = ("a o e i u v ai ei ui ao ou iu ie ve er an en in un vn van ang eng ing ong ia iao ian iang iong ua uai uan uang ueng uo ir iz").split()
_INITIALS = "b p m f d t n l g k h j q x zh ch sh r z c s".split()
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", "_", "?", "!", *_INITIALS, *_FINALS)
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_SAME = {"ii": "iz", "iii": "ir", "iou": "iu", "uei": "ui", "uen": "un", "eh": "ie", "io": "iao"}  # chibi-cn-tts: chibi-zh
# One or two syllables alone come out nearly silent ("我"), as the model learned from whole sentences. A pause before them and none after them
# helps; these syllables (measured among all 1214) also need two question marks at the end.
_QUIET = frozenset(("a5 bu2 can3 ciz3 cun3 fu3 guang3 guo5 hu3 huai4 huang3 iang3 kuang1 kuang2 kuang3 kun3 lie5 o5 pu4 qiang4 qv3 "
                    "sa3 shu2 shua3 shuai3 siz3 ta3 ti1 tong3 tu3 tuo2 tuo3 u3 uang1 uang2 uang3 uo3 van3 vn3 xve3 ziz3").split())
NothingToPronounce = frontends.load("zh_yq").NothingToPronounce


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def phonemize(sentence):
    other = frontends.load("zh_yq")
    phones = other.phonemize(sentence)
    ids, tones = [], []
    for symbol, tone in zip((other.SYMBOLS[i] for i in phones.ids), phones.stress):
        symbol = _SAME.get(symbol, symbol)
        if symbol == "rr":  # it has no r-coloured ending
            continue
        ids.append(_ID[symbol])
        tones.append(tone if symbol in _FINALS else 0)  # a consonant has no tone here
    finals = [tone for i, tone in zip(ids, tones) if SYMBOLS[i] in _FINALS]
    if 0 < len(finals) < 3 and ids[0] == _ID["<bos>"] and ids[-1] == _ID["<eos>"]:
        body, high, marks = ids[1:-1], tones[1:-1], []
        while SYMBOLS[body[-1]] in "_?!":
            marks = [body.pop()] + marks
            high.pop()
        marks = [i for i in marks if SYMBOLS[i] != "_"]
        spoken = "".join(SYMBOLS[i] for i in body) + str(high[-1])
        if spoken == "uang3":  # 往, 网: quiet in every other way of writing them
            body, high, marks = [_ID["_"], _ID["u"], _ID["ang"]], [0, 3, 3], [_ID["<sp>"]]
        elif len(finals) == 1 and spoken in _QUIET:
            marks = [_ID["?"]] * 2
        body, high = [*body, *marks], [*high, *[0] * len(marks)]
        ids, tones = [ids[0], _ID["_"], *body, ids[-1]], [0, 0, *high, 0]
    return SimpleNamespace(ids=ids, stress=tones)
