"""Tiny Voca Fast for Android: English for datmt24's pocket-voices, whose model has 52 sounds of its own. The text is read as for the other
English voices (dizione, with all settings); here its sounds become that model's, as its tokenizer (en/adapter.js of the author's demo) lays
them out: 1 main stress, 2 second stress, 3 no stress on a vowel, and the place in the syllable: 0 before, 1 the vowel, 2 after, 3 no sound."""
from dizione.symbols import SYMBOLS as _DIZIONE

SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", ",", ".", "?", "!", ";", ":", "—",
           "p", "b", "t", "d", "k", "ɡ", "tʃ", "dʒ", "f", "v", "θ", "ð", "s", "z", "ʃ", "ʒ", "h", "m", "n", "ŋ", "l", "ɹ", "j", "w",
           "ɑ", "æ", "ʌ", "ə", "ɔ", "aʊ", "aɪ", "ɛ", "ɝ", "ɚ", "eɪ", "ɪ", "i", "oʊ", "ɔɪ", "ʊ", "u")
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_VOWELS = frozenset(SYMBOLS[35:])
_AS = {"ɾ": "t", "ʔ": "t", "ɐ": "ə", "ᵻ": "ɪ", "iː": "i", "ɑː": "ɑ", "ɔː": "ɔ", "uː": "u", "ɜː": "ɝ", "iə": "i ə", "oː": "ɔ",
       "ɑːɹ": "ɑ ɹ", "ɔːɹ": "ɔ ɹ", "oːɹ": "ɔ ɹ", "ɪɹ": "ɪ ɹ", "ɛɹ": "ɛ ɹ", "ʊɹ": "ʊ ɹ", "aɪɚ": "aɪ ɚ", "aɪə": "aɪ ə", "əl": "ə l", "n̩": "ə n",
       "(": ",", ")": ",", "…": "—", '"': "", "'": "", "<unk>": ""}
_ONSETS = {a + b for a in "pbkɡf" for b in "lɹ"} | {"tɹ", "dɹ", "θɹ", "ʃɹ", "θl", "ʃl"} | {a + "w" for a in "tdθskɡhʃ"} \
    | {"s" + b for b in "ptkmnflw"} | {a + "j" for a in "pbtdkɡfvmnhθszl"} \
    | {"s" + b + c for b in "ptk" for c in "lɹwj"} - {"stl", "stw"}


def _word(sounds):
    """[[symbol, stress]] of one word -> [(id, tone + 16 * place)]."""
    vowels = [i for i, (s, _) in enumerate(sounds) if s in _VOWELS]
    if vowels and not any(sounds[i][1] for i in vowels):  # "is", "was": stressed in the dictionary the model learned from
        full = [i for i in vowels if sounds[i][0] not in ("ə", "ɚ")]
        if full:
            sounds[full[0]][1] = 1
    place = [2] * len(sounds)
    for i in range(vowels[0] if vowels else 0):
        place[i] = 0
    for i in vowels:
        place[i] = 1
        symbol, stress = sounds[i]
        sounds[i] = [{("ʌ", 0): "ə", ("ɝ", 0): "ɚ"}.get((symbol, stress)) or (
            {"ə": "ʌ", "ɚ": "ɝ"}.get(symbol, symbol) if stress else symbol), stress]
    for a, b in zip(vowels, vowels[1:]):
        for n in (3, 2, 1):  # as many of the sounds before a vowel as can begin a word
            cluster = [s for s, _ in sounds[b - n:b]]
            if b - n > a and (cluster != ["ŋ"] if n == 1 else "".join(cluster) in _ONSETS):
                place[b - n:b] = [0] * n
                break
    return [(_ID[s], (({1: 1, 2: 2}.get(stress, 3) if s in _VOWELS else 0) + 16 * place[i])) for i, (s, stress) in enumerate(sounds)]


def convert(ids, stress) -> list:
    """Inputs for the other English models -> [ids, packed], as Engine.kt takes them for the pocket-voices models."""
    out, word = [(_ID["<bos>"], 48)], []

    def add(mark):
        if word:
            out.extend(_word(word))
            word.clear()
        last = SYMBOLS[out[-1][0]]
        if mark == "<sp>" and out[-1][0] < 11 or last == mark or last == "<bos>" and mark != "<eos>":
            return
        if mark != "<sp>" and (last == "<sp>" or mark != "<eos>" and last in (",", "—")):
            out.pop()
            if SYMBOLS[out[-1][0]] == mark:
                return
        out.append((_ID[mark], 48))

    for token, level in zip(ids[1:-1], stress[1:-1]):
        symbol = _DIZIONE[token]
        for k, part in enumerate(_AS.get(symbol, symbol).split()):
            if _ID[part] > 10:
                if part == "ɹ" and word and word[-1][0] in ("ɚ", "ɝ") and symbol == "ɹ" :
                    continue  # "ladder is": the sound that joins them is in the vowel already
                word.append([part, level if k == 0 or part not in _VOWELS else 0])
            else:
                add(part)
    add("<eos>")
    return [[i for i, _ in out], [p for _, p in out]]
