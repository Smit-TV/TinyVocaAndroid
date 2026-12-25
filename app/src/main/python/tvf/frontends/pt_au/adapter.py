"""Tiny Voca Fast for Android: Brazilian Portuguese for the voice Dora of aula-voice. Numbers, signs, addresses and spelling are those of
../pt_sf. The sounds of a word are those of the voice's own rules (../aula/portuguese.py); where they leave a choice, as for the open or
closed vowel of "jogo", the word list of ../pt_sf decides, else eSpeak NG, which also says the words that are not Portuguese."""
import difflib
import functools
import re
import unicodedata

from tvf import frontends
from tvf.frontends import aula, espeakcli
from tvf.frontends.aula import NothingToPronounce, SYMBOLS, espeak, portuguese  # noqa: F401

_brazil = frontends.load("pt_sf")
_engine = _brazil.engine
LETTERS, expand = _brazil.LETTERS, _brazil.expand
_SIGNS = {**_brazil._SIGNS, "*": "asterisco", "<": "menor que", ">": "maior que", "|": "barra vertical", "$": "dólares", "€": "euros"}
_KOKORO = (("tʃ", "ʧ"), ("dʒ", "ʤ"), ("ts", "ʦ"))
_ACCENTED = {"a": "áã", "e": "éê", "o": "óô"}
_ALIKE = str.maketrans({"ɪ": "i", "ʊ": "u", "r": "ɾ", "ɐ": "a", "ʧ": "t", "ʤ": "d"})


def frontend_fingerprint():
    return aula.fingerprint("aula-pt")


def _by_espeak(word):
    said = re.sub(r"\([a-z-]+\)|_", "", espeakcli.ipa(word, "pt-br")).replace("  ", " ")
    for old, new in _KOKORO:
        said = said.replace(old, new)
    found = espeak.convert(unicodedata.normalize("NFD", said), "pt-BR", [word] * (said.count(" ") + 1))
    return espeak.text(found) if found else ""


def _nearest(options, said):
    said = said.translate(_ALIKE)
    return max(options, key=lambda option: difflib.SequenceMatcher(None, option.translate(_ALIKE), said, False).ratio())


def _spelled(letters):
    """The names of the letters, the last one stressed."""
    return re.sub("ˈ(?=.*ˈ)", "ˌ", "".join(portuguese.LETTERS[c] for c in letters.upper()))


@functools.lru_cache(maxsize=20000)
def dictionary(word):
    parts = portuguese.suffixed(word)
    if parts and "z" == word[len(parts[0])]:  # "cafezinho": "café"
        parts = next((parts[0][:-1] + c for c in _ACCENTED.get(parts[0][-1:], "") if parts[0][:-1] + c in _engine.lexicon()), parts[0]), parts[1]
    if parts and parts[0] and portuguese.read(parts[0]) and word not in ("cozinha", "vizinho", "vizinha", "vizinhos", "vizinhas", "sozinho", "sozinha", "sozinhos", "sozinhas"):
        return dictionary(parts[0]).replace("ˈ", "ˌ") + parts[1]
    options = portuguese.read(word)
    known = _engine.lexicon().get(word)
    if options and (known or portuguese.native(word)):
        if len(options) == 1:
            return options[0]
        if known:
            return _nearest(options, "".join("ˈ" * stress + _short(sound) for sound, stress in known))
        usual = portuguese.usual(word, "", options)
        return usual or _nearest(options, _by_espeak(word) or options[0])
    return _by_espeak(word) or (options[0] if options else "")


def _short(sound):
    return {"tʃ": "ʧ", "dʒ": "ʤ"}.get(sound, unicodedata.normalize("NFD", sound))


def _word(written, last):
    """The sounds of a word as it is written; `last`: nothing is said after it without a pause."""
    word = written.lower()
    if written.isascii() and len(written) > 1:
        small = written.isupper() and len(written) <= 5 and word not in _engine.AS_WORD and (word in _engine.SPELLED or word not in _engine.lexicon())
        if small or not re.search("[aeiouy]", word):
            return _spelled(word)
        if re.fullmatch("[A-Z]{2,5}s", written) and word[:-1] not in _engine.AS_WORD:
            return _spelled(word[:-1]) + "s"
        if re.search("[A-Z]{2}", written) and word not in _engine.lexicon():
            return "".join(_word(part, last) for part in _engine._CAPS_RUNS.findall(written))
    if len(word) == 1 and word.upper() in portuguese.LETTERS and word not in "aeoà":
        return portuguese.LETTERS[word.upper()]
    if last and word in portuguese.STRONG:
        return portuguese.STRONG[word]
    if not last and word in portuguese.WEAK:
        return portuguese.WEAK[word]
    said = dictionary(word)
    return said.replace("ˈ", "ˌ") if not last and word in portuguese.HALF else said


def phonemize(text):
    text = _brazil._ADDRESS.sub(_brazil._address, _brazil._portuguese_letters(text))
    text = re.sub(r"(?<![\w.,-])[-−](?=\d)", "menos ", text)
    text = re.sub(r"(?<=\w)[-—](?=\w)", " ", _engine._clean(text))
    runs = set()
    text = re.sub("[/@_=&%#+~*<>|$€]", lambda m: f" {_SIGNS[m.group(0)]} ", text)
    found = re.findall(r"[^\W\d_]+|[.,;:!?…—()]", text)
    text_words = []
    for part in found:  # "vitamina A", "A P I": letters, not the small words
        alone = len(part) == 1 and part.isupper() and part.isascii() and (text_words and text_words[-1][0].isalpha())
        if alone and re.fullmatch("[A-Z]+", text_words[-1]) and (len(text_words[-1]) == 1 or text_words[-1] in runs):
            runs.add(text_words[-1] + part)
            text_words[-1] += part
        else:
            if alone:
                runs.add(part)
            text_words.append(part)
    found = text_words
    words = [_spelled(part) if part in runs else _word(part, i + 1 == len(found) or not found[i + 1][0].isalpha()) if part[0].isalpha() else None for i, part in enumerate(found)]
    parts = []
    for i, (part, said) in enumerate(zip(found, words)):
        if said is None:
            parts.append((True, part))
        elif said:
            parts.append((False, portuguese.join(said, words[i + 1] or "") if i + 1 < len(words) else said))
    return aula.tokens(parts)
