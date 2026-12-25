"""Tiny Voca Fast for Android: Japanese text as the inputs of gachimoto's tiny-voca-ja (written for this app).

The model was trained with the phonemes and accent phrases of pyopenjtalk-plus, whose dictionary is too big for a phone. Here
chibi-yomi reads the text, as for the chibi-tts voices (../ja_ch): its phonemes have the same names. They become the model's
symbols as in the project's own experiments/frontend-swap/oj_frontend.py (Apache-2.0)."""
import hashlib
import json
from types import SimpleNamespace

from tvf import frontends

_chibi = frontends.load("ja_ch")
LETTERS, NothingToPronounce, prepare = _chibi.LETTERS, _chibi.NothingToPronounce, _chibi.prepare
#: the fingerprint of the published model.json ("oj-en-1"); its symbols are compared as well
ACCEPTED = ("bca0b6c0ff471d257a723e3d903d115f3e79780bdba2685905c7eb20373a60ff",)
_ENGLISH = ("p b t d k ɡ f v θ ð s z ʃ ʒ h m n ŋ l ɹ j w tʃ dʒ ɾ ʔ ə ɐ ɚ ᵻ ɪ i iː ɛ æ ʌ ɑː ɔ ɔː ʊ uː ɜː eɪ aɪ ɔɪ oʊ aʊ iə oː ɑːɹ ɔːɹ oːɹ ɪɹ ɛɹ ʊɹ "
            "aɪɚ aɪə əl n̩").split()
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *",.?!;:\"'()—…", *_ENGLISH, "ɯᵝ", "ɽ", "ɕ", "ɴ", "tɕ", "ɸ", "dʑ", "kʲ")
_IDS = {symbol: i for i, symbol in enumerate(SYMBOLS)}
_VOWELS = {"a": "æ", "i": "i", "u": "ɯᵝ", "e": "eɪ", "o": "oʊ"}
_PHONES = {**{c: c for c in "k s z t d n h b p m w v".split()}, "g": "ɡ", "y": "j", "r": "ɽ", "sh": "ɕ", "ch": "tɕ", "j": "dʑ", "ts": "t s", "f": "ɸ", "N": "ɴ",
           "ky": "kʲ", "gy": "ɡ j", "ny": "n j", "hy": "h j", "by": "b j", "py": "p j", "my": "m j", "ry": "ɽ j", "dy": "d j", "ty": "t j", "fy": "ɸ j",
           "kw": "k w", "gw": "ɡ w"}
_MARKS = {"_": ",", "?": "?", "!": "!"}


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def phonemize(sentence):
    if len(sentence) > _chibi._LONGEST:
        return SimpleNamespace(ids=[0] * 513, stress=[0] * 513)  # more than a voice takes: api.py cuts it
    symbols, _ = _chibi.read(sentence)
    out, stressed = [("<bos>", 0)], False
    for i, symbol in enumerate(symbols[1:-1], 1):
        if symbol in _MARKS:
            if out[-1][0] == "<sp>":
                out.pop()
            if out[-1][0] not in (",", "?", "!", "<bos>"):
                out.append((_MARKS[symbol], 0))
            stressed = False
        elif symbol == "<sp>":
            if out[-1][0] not in (",", "?", "!", "<bos>", "<sp>"):
                out.append(("<sp>", 0))
            stressed = False
        elif symbol in _VOWELS:
            out.append((_VOWELS[symbol], 0 if stressed else 1))
            stressed = True
        elif symbol == "cl":  # a doubled consonant
            after = symbols[i + 1]
            if after in _PHONES:
                out.append(({"ch": "t", "j": "d"}.get(after) or _PHONES[after].split()[0], 0))
        else:
            out += [(phone, 0) for phone in _PHONES[symbol].split()]
    if out[-1][0] == "," and sentence.strip()[-1:] not in tuple("、，,;:"):  # the pause at the end of a sentence
        out[-1] = (".", 0)
    if len(out) < 2 or not any(s in _IDS and s not in _MARKS.values() for s, _ in out[1:]):
        raise NothingToPronounce(sentence)
    out.append(("<eos>", 0))
    return SimpleNamespace(ids=[_IDS[s] for s, _ in out], stress=[s for _, s in out], symbols=[s for s, _ in out])
