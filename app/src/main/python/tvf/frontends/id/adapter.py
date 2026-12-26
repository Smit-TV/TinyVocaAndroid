"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-id, whose published files (frontend_id.py, here text.py, and tokenisasi.py) are
next to this one. They leave out signs they have no rule for, "https://", what follows "?" in an address and letters of other languages; here
those are said. Long numbers are amounts, and words without a vowel are spelled."""
import re
import unicodedata
from types import SimpleNamespace

from . import text, tokenisasi

SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", ",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…", "n", "t", "m", "k", "r", "s", "d", "l",
           "b", "p", "ŋ", "h", "ʔ", "j", "ɡ", "dʒ", "ɲ", "tʃ", "w", "f", "v", "x", "z", "ʃ", "a", "i", "ə", "u", "o", "e", "aɪ", "aʊ", "eɪ", "oɪ")
_NAMES = text.DATA["aturan"]["huruf"]
LETTERS = {letter: text.DATA["huruf_baca"].get(name, name) for letter, name in _NAMES.items()}
_SIGNS = {"/": "garis miring", "\\": "garis miring terbalik", "@": "at", "_": "garis bawah", "=": "sama dengan", "&": "dan", "#": "pagar", "+": "plus",
          "~": "tilde", "%": "persen", "°": "derajat", "*": "bintang", "|": "garis tegak", "^": "topi", "<": "kurang dari", ">": "lebih dari", "$": "dolar",
          "€": "euro", "£": "pound", "¥": "yen", "§": "pasal", "©": "hak cipta", "®": "merek terdaftar", "™": "merek dagang", "±": "kurang lebih",
          "≤": "kurang dari atau sama dengan", "≥": "lebih dari atau sama dengan", "≠": "tidak sama dengan", "≈": "kira-kira", "×": "kali", "÷": "dibagi",
          "→": "panah kanan", "←": "panah kiri", "•": "bulatan", "√": "akar", "∞": "tak hingga", "µ": "mikro"}
_IN_ADDRESS = {**_SIGNS, ".": "titik", "-": "strip", ":": "titik dua", "?": "tanda tanya", ",": "koma", "!": "tanda seru", ";": "titik koma"}
_SAID = re.compile("[" + re.escape("".join(_SIGNS)) + "]")
_FOREIGN = str.maketrans({"ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ø": "o", "Ø": "O", "ß": "ss", "æ": "e", "Æ": "E", "œ": "e", "Œ": "E", "ı": "i", "ð": "d",
                          "Ð": "D", "þ": "t", "Þ": "T", "’": "'"})
_ADDRESS = re.compile(r"(?:https?://|www\.)[^\s]+", re.IGNORECASE)
_HUMMED = re.compile("h+m+|s+t+|p+s+t+|b+r+|s+h+|m+h*m+", re.IGNORECASE)  # said, not spelled
_expand = True


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    """The one of the model; api.py compares the symbols as well."""
    return "0e0373fbc28480b10de57ad7485839c101826bec238cb91ecbf6f9bbd510c99a"


class _Normal(text.Normal):
    def alamat_kata(self, address):
        said = []
        for part in re.findall(r"[A-Za-z]+|[0-9]+|\S", address):
            if part in _IN_ADDRESS:
                said.append(_IN_ADDRESS[part])
            elif part.isdigit():
                said.append(self.digit(part) if part[0] == "0" and len(part) > 1 else self.bulat(part))
            elif not part.isascii():
                said.append(part)
            else:
                said.append(super().alamat_kata(part))
        return " ".join(said)

    def alamat(self, said):
        def whole(match):
            address = match[0]
            end = re.search(r"[.,;:!?)\"']*$", address)[0]
            return " " + self.alamat_kata(address[:len(address) - len(end)].replace("://", " titik dua garis miring garis miring ", 1)) + end
        return super().alamat(_ADDRESS.sub(whole, said))

    def singkat(self, said):
        return super().singkat(said) if _expand else said

    def percakapan(self, said):
        return super().percakapan(said) if _expand else said

    def angka(self, number):
        """A bare number of ten digits or more is an amount too; from 19 digits on, and with a zero in front, it is read digit by digit."""
        whole, comma, part = number.partition(",")
        if whole.isdigit() and len(whole) >= 10 and whole[0] != "0":
            return self.bulat(whole) + (" koma " + self.digit(part) if part else "")
        return super().angka(number)

    def bersih(self, said):
        said = self.p("(?<![A-Za-z])dan/atau(?![A-Za-z])", True).sub("dan atau", said)
        said = _SAID.sub(lambda m: f" {_SIGNS[m[0]]} ", self.p(r"(?<=[A-Za-z]) ?/ ?(?=[A-Za-z]{2})").sub(" atau ", said))
        return super().bersih(said)


def _spelled(match):
    word = match[0]
    if len(word) < 2 or re.search("[aiueoyà-öø-ÿ]", word, re.IGNORECASE) or _HUMMED.fullmatch(word):
        return word
    return " ".join(_NAMES.get(letter, letter) for letter in word.lower())


_normal = _Normal(text.DATA)
_ucap = text.Ucap(text.DATA)


def expand(on):
    """Settings > Abbreviations: in full, or as written."""
    global _expand
    _expand = on


def in_full(written):
    """"Jl. Merdeka" in full first, or its stop would end a sentence."""
    return "\n".join(_normal.singkat(line) for line in written.split("\n"))


def _plain(letter):
    """"ź" without its mark: text.py knows the letters up to "ÿ"."""
    return letter if letter < "\u0100" else "".join(c for c in unicodedata.normalize("NFD", letter) if not unicodedata.combining(c))


def in_words(sentence):
    said = _normal("".join(map(_plain, unicodedata.normalize("NFC", sentence).translate(_FOREIGN))))
    return re.sub(r"(?<![^\W\d_])[^\W\d_]+(?![^\W\d_])", _spelled, said)


_VOWELS = {"a", "i", "ə", "u", "o", "e", "aɪ", "aʊ", "eɪ", "oɪ"}


def phonemize(sentence):
    ids, stress = tokenisasi.token(in_words(sentence), _ucap.kata, SYMBOLS)
    if not ids:
        raise NothingToPronounce(sentence)
    keep = [i for i, symbol in enumerate(ids) if symbol != 4]  # a sound it has not learned
    ids, stress = [ids[i] for i in keep], [stress[i] for i in keep]
    if sum(SYMBOLS[i] in _VOWELS for i in ids) == 1 and SYMBOLS[ids[0]] == "<bos>" and SYMBOLS[ids[-2]] == ".":
        # one syllable alone ("a") is nearly silent in one of the voices; between two dashes it is as loud as the others
        dash = SYMBOLS.index("—")
        ids, stress = [ids[0], dash, *ids[1:-2], dash, ids[-1]], [stress[0], 0, *stress[1:]]
    return SimpleNamespace(ids=ids, stress=stress)
