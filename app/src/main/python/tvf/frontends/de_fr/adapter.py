"""Tiny Voca Fast for Android: German text as the inputs of Fraunhofer IEM's tiny-voca-de-en (written for this app).

The model was trained with the readings of Phony: a dictionary made from the MFA German dictionary. The package de-words has that
dictionary; it is searched in the file. Numbers, abbreviations, signs, addresses and spelled words are written out as for the
apptor voices (../de_ap), whose reading model also reads the words the dictionary does not have: its sounds are renamed here to
those Phony has in the same places. The English voices of the model use the app's own English front end."""
import hashlib
import json
import mmap
import re
from collections import namedtuple
from functools import lru_cache

from tvf import frontends

_german = frontends.load("de_ap")
LETTERS, NothingToPronounce = _german.LETTERS, _german.NothingToPronounce
in_full, expand = _german.in_full, _german.expand

PACKAGE = "de-words"
Phonemized = namedtuple("Phonemized", "ids stress symbols")
_ENGLISH = ("p b t d k ɡ f v θ ð s z ʃ ʒ h m n ŋ l ɹ j w tʃ dʒ ɾ ʔ ə ɐ ɚ ᵻ ɪ i iː ɛ æ ʌ ɑː ɔ ɔː ʊ uː ɜː eɪ aɪ ɔɪ oʊ aʊ iə oː ɑːɹ ɔːɹ oːɹ ɪɹ ɛɹ ʊɹ "
            "aɪɚ aɪə əl n̩").split()
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *",.?!;:\"'()—…", *_ENGLISH, "ʁ", "ç", "x", "ts", "pf", "a", "aː", "eː", "yː", "øː", "œ", "ʏ")
_IDS = {symbol: i for i, symbol in enumerate(SYMBOLS)}
#: the sounds of the dictionary, each by one character
PHONES = {**{c: c for c in "pbtdkɡfvszʃhmnŋljəɐɪɛɔʊʁçxaœʏ"}, "A": "aː", "E": "eː", "I": "iː", "O": "oː", "U": "uː", "Y": "yː", "Ø": "øː",
          "1": "aɪ", "2": "aʊ", "3": "ɔɪ", "4": "ts", "5": "pf", "6": "tʃ", "8": "n̩", "9": "eɪ", "0": "oʊ", "L": "əl"}
_CODES = {phone: c for c, phone in PHONES.items()}
_FULL = "ɪɛɔʊaœʏAEIOUYØ12390"  # the vowels that can be stressed
# The names of letters: some are other words in the dictionary, or stand there without their vowel.
_NAMES = {"ah": "'A", "be": "b'E", "zeh": "4'E", "de": "d'E", "eh": "'E", "eff": "'ɛf", "ge": "ɡ'E", "ha": "h'A", "ih": "'I", "jott": "j'ɔt", "ka": "k'A",
          "ell": "'ɛl", "emm": "'ɛm", "enn": "'ɛn", "oh": "'O", "peh": "p'E", "kuh": "k'U", "err": "'ɛʁ", "ess": "'ɛs", "te": "t'E", "uh": "'U",
          "vau": "f'2", "weh": "v'E", "iks": "'Iks", "ypsilon": "'ʏpsɪlOn", "zett": "4'ɛt", "äh": "'E", "öh": "'Ø", "üh": "'Y", "esszett": "ɛs4'ɛt"}
# English words of phones and computers, which the dictionary often has as if they were German ("Bluetooth" as "blu-ot").
_LOANS = dict(line.split() for line in """bluetooth bl'UtUs|email 'Im9l|e-mail 'Im9l|emails 'Im9ls|e-mails 'Im9ls|gmail dʃ'Im9l|mail m'9l|mails m'9ls|provider pʁOv'1dɐ
launcher l'ɔn6ɐ|touchscreen t'a6skʁIn|talkback t'ɔkbɛk|button b'atən|buttons b'atəns|tab t'ɛp|tabs t'ɛps|timer t'1mɐ|checkbox 6'ɛkbɔks|desktop d'ɛsktɔp
homepage h'Ompɛdʃ|podcast p'ɔtkast|podcasts p'ɔtkasts|manager m'ɛnɛdʃɐ|job dʃ'ɔp|jobs dʃ'ɔps|chef ʃ'ɛf|chefs ʃ'ɛfs|shop ʃ'ɔp|shops ʃ'ɔps|teenager t'InEdʃɐ
chance ʃ'aŋsə|chancen ʃ'aŋsən|restaurant ʁɛstOʁ'aŋ|restaurants ʁɛstOʁ'aŋs|widget v'ɪdʃət|widgets v'ɪdʃəts|chrome kʁ'Om|scan sk'ɛn|wlan v'ElAn|wifi v'1f1
offline 'ɔfl1n|google ɡ'Uɡəl|whatsapp v'ɔtsɛp|reader ʁ'Idɐ|screenreader skʁ'InʁIdɐ""".replace("\n", "|").split("|"))
#: eSpeak NG's sounds, as the reading model of the apptor voices gives them, by the characters above
_RENAMED = {"ɑː": "A", "ɑ": "a", "r": "ʁ", "ɾ": "ʁ", "ɜ": "ɐ", "??": "ʊʁ", "ʊɐ": "ʊʁ", "ɔø": "3", "ɛː": "E", "y": "ʏ", "i": "ɪ", "w": "v", "ʒ": "ʃ", "dʒ": "dʃ"}

_SHORT = {"O": "ɔ", "U": "ʊ", "I": "ɪ", "E": "ɛ"}


class _Dictionary:
    """words.tsv: "word TAB sounds", sorted by the bytes of the word."""

    def __init__(self, path):
        with open(path, "rb") as file:
            self.data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)

    @lru_cache(maxsize=8192)
    def find(self, word):
        data, wanted = self.data, word.encode("utf-8")
        low, high = 0, len(data)
        while low < high:  # to the first line whose word is not before the wanted one
            start = data.rfind(b"\n", low, (low + high) // 2) + 1 or low
            end = data.find(b"\n", start) + 1 or len(data)
            if data[start:end].partition(b"\t")[0] < wanted:
                low = end
            else:
                high = start
        found, _, sounds = data[low:data.find(b"\n", low) + 1 or len(data)].rstrip(b"\n").partition(b"\t")
        return sounds.decode("utf-8") if found == wanted else None


_dictionary = None


def prepare(voices):
    global _dictionary
    _german.prepare(voices)
    _dictionary = _Dictionary(voices / PACKAGE / "words.tsv")


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def _renamed(units, written=False):
    """The reading model's [(sound, stress)] as the dictionary would write it. written: by hand, with the right lengths."""
    word = ""
    for phone, level in units:
        code = _RENAMED.get(phone) or _CODES.get(phone) or "".join(_RENAMED.get(c, c) for c in phone if c in PHONES)
        if not level and word and not written:
            code = _SHORT.get(code, code)  # only stressed vowels are long
        word += "'" * (level == 1) + code
    word = word.replace("pf", "5").replace("4jO", "4ɪO")
    word = re.sub(f"(?<=[AEIOUYØ])ʁ(?![{_FULL}ə'])", "ɐ", word)
    word = re.sub("^('?)fɛʁ(?=.)", r"\1fɛɐ", word)
    return _one_stress(word)


def _one_stress(word):
    first = word.find("'")
    if first < 0:
        return re.sub(f"(?=[{_FULL}])", "'", word, count=1)
    return word[:first + 1] + word[first + 1:].replace("'", "")


def _known(word):
    """The sounds of a word of the dictionary, or None."""
    english = _german.g2p_de._ENGLISH_LOWER.get(word)
    return _LOANS.get(word) or english and _renamed(_german.g2p_de._units(english), True) or _dictionary.find(word) or _dictionary.find(word.replace("ß", "ss"))


@lru_cache(maxsize=4096)
def _compound(word):
    """The sounds of a word made of words of the dictionary ("Batterie-stands-anzeige"), or None. Of all the ways to cut it, the one
    with the longest shortest part, an "s" between the parts allowed; short parts mislead."""
    best, sound = 0, None
    for i in range(4, len(word) - 3) if len(word) < 45 else ():
        end = _known(word[i:]) or (_compound(word[i:]) if len(word) - i > 11 else None)
        if not end or "'" not in end:
            continue
        start = _known(word[:i]) or (word[i - 1] == "s" and i > 5 and (_known(word[:i - 1]) or "") + "s")
        if start and len(start) > 1 and "'" in start and min(i, len(word) - i) > best:
            best, sound = min(i, len(word) - i), start + end.replace("'", "")
    return sound


_DIGITS = "ein|zwei|drei|vier|fünf|sechs|sieben|acht|neun"
_BELOW_100 = f"(?:(?:{_DIGITS})und)?(?:zwanzig|dreißig|vierzig|fünfzig|sechzig|siebzig|achtzig|neunzig)|(?:drei|vier|fünf|sech|sieb|acht|neun)?zehn|elf|zwölf|eins|{_DIGITS}"
_NUMBER = re.compile(f"(?:(?:(?:{_BELOW_100})?(?:hundert|tausend)(?:und(?!$))?)+)(?:{_BELOW_100})?(?:st?e?[nrsm]?|te[nrsm]?)?")
_GROUP = re.compile(".*?(?:hundert|tausend)(?:und)?|.+")


@lru_cache(maxsize=4096)
def sounds(word):
    """The sounds of a word; of a long number in words, with "_" between its parts."""
    low = word.lower()
    known = _NAMES.get(low) or _known(low)
    if known:
        return known
    if _NUMBER.fullmatch(low):
        groups = _GROUP.findall(low)
        if len(groups) > 1:
            return "_".join(map(sounds, groups))
    return _compound(low) or _renamed(_german.g2p_de.word(word))


def _word(word):
    """The sounds of a word, which can have "-" or "'" inside, in the parts it is read in."""
    if _known(word.lower()):
        return [sounds(word)]
    ending = re.search("(?<=[^\\W\\d_])'([smn])$", word)  # "geht's"
    parts = [part for whole in re.findall("(?i:e-mails?(?=-)|[^'-]+)", word[:ending.start()] if ending else word) for part in sounds(whole).split("_") if part]
    if ending and parts:
        parts[-1] += ending.group(1)
    return parts


def phonemize(text):
    symbols, stress = ["<bos>"], [0]
    for mark, piece in _german.pieces(text):
        if mark:
            # the model knows no other marks; a bracket or a dash is a short pause, quotation marks are nothing
            mark = {"(": ",", ")": ",", "—": ",", "…": "."}.get(piece, piece)
            if mark in ",.?!;:" and (len(symbols) > 1 or mark in "?!") and not symbols[-1] == mark:
                if symbols[-1] == "," or symbols[-1] == ";":  # "(so)." is one pause
                    symbols[-1] = mark
                elif not (mark in ",;:" and symbols[-1] in (".", "?", "!", ";", ":")):
                    symbols.append(mark)
                    stress.append(0)
            continue
        for word in piece.split():
            for part in _word(word):
                if len(symbols) > 1 and symbols[-1] not in (",", ".", "?", "!", ";", ":"):
                    symbols.append("<sp>")
                    stress.append(0)
                level = 0
                for c in part:
                    if c == "'":
                        level = 1
                        continue
                    symbols.append(PHONES[c])
                    stress.append(level)
                    level = 0
    if not any(s in _CODES for s in symbols):
        raise NothingToPronounce("the text has nothing to pronounce")
    symbols.append("<eos>")
    stress.append(0)
    return Phonemized(tuple(_IDS[s] for s in symbols), tuple(stress), tuple(symbols))
