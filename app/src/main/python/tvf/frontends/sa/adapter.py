"""Tiny Voca Fast for Android: what api.py needs of this front end (numbers in words, names of the vowel signs). The published file is text.py.

The numbers up to 99 are those of indic-numtowords (AI4Bharat, MIT), with ṣaṭ before a voiceless sound as the grammar has it."""
import re
from types import SimpleNamespace

from . import text
from .text import SYMBOLS, frontend_fingerprint  # noqa: F401


class NothingToPronounce(ValueError):
    pass


_SMALL = """शून्यम् एकम् द्वे त्रीणि चत्वारि पञ्च षट् सप्त अष्ट नव दश एकादश द्वादश त्रयोदश चतुर्दश पञ्चदश षोडश सप्तदश अष्टादश नवदश
विंशतिः एकविंशतिः द्वाविंशतिः त्रयोविंशतिः चतुर्विंशतिः पञ्चविंशतिः षड्विंशतिः सप्तविंशतिः अष्टाविंशतिः नवविंशतिः
त्रिंशत् एकत्रिंशत् द्वात्रिंशत् त्रयस्त्रिंशत् चतुस्त्रिंशत् पञ्चत्रिंशत् षट्त्रिंशत् सप्तत्रिंशत् अष्टात्रिंशत् नवत्रिंशत्
चत्वारिंशत् एकचत्वारिंशत् द्विचत्वारिंशत् त्रिचत्वारिंशत् चतुश्चत्वारिंशत् पञ्चचत्वारिंशत् षट्चत्वारिंशत् सप्तचत्वारिंशत् अष्टचत्वारिंशत् नवचत्वारिंशत्
पञ्चाशत् एकपञ्चाशत् द्विपञ्चाशत् त्रिपञ्चाशत् चतुःपञ्चाशत् पञ्चपञ्चाशत् षट्पञ्चाशत् सप्तपञ्चाशत् अष्टपञ्चाशत् नवपञ्चाशत्
षष्टिः एकषष्टिः द्विषष्टिः त्रिषष्टिः चतुःषष्टिः पञ्चषष्टिः षट्षष्टिः सप्तषष्टिः अष्टषष्टिः नवषष्टिः
सप्ततिः एकसप्ततिः द्विसप्ततिः त्रिसप्ततिः चतुःसप्ततिः पञ्चसप्ततिः षट्सप्ततिः सप्तसप्ततिः अष्टसप्ततिः नवसप्ततिः
अशीतिः एकाशीतिः द्व्यशीतिः त्र्यशीतिः चतुरशीतिः पञ्चाशीतिः षडशीतिः सप्ताशीतिः अष्टाशीतिः नवाशीतिः
नवतिः एकनवतिः द्विनवतिः त्रिनवतिः चतुर्नवतिः पञ्चनवतिः षण्णवतिः सप्तनवतिः अष्टनवतिः नवनवतिः""".split()
# how many of them: one, two, three and more (neuter; koṭi is feminine)
_SCALES = ((10 ** 7, "कोटिः", "द्वे कोटी", "कोटयः"), (10 ** 5, "लक्षम्", "द्वे लक्षे", "लक्षाणि"),
           (10 ** 3, "सहस्रम्", "द्वे सहस्रे", "सहस्राणि"), (100, "शतम्", "द्वे शते", "शतानि"))
_FEMININE = {3: "तिस्रः", 4: "चतस्रः"}


def cardinal(number: int) -> str:
    words = []
    for size, one, two, many in _SCALES:
        count, number = divmod(number, size)
        if count > 2:
            words += [_FEMININE[count] if size == 10 ** 7 and count in _FEMININE else cardinal(count), many]
        elif count:
            words.append(one if count == 1 else two)
    if number or not words:
        words.append(_SMALL[number])
    return " ".join(words)


def _number(match):
    whole, _, fraction = match[0].replace(",", "").partition(".")
    if len(whole) > 12 or len(whole) > 1 and whole[0] == "0":
        said = " ".join(_SMALL[int(d)] for d in whole)
    else:
        said = cardinal(int(whole))
    if fraction:
        said += " दशमलव " + " ".join(_SMALL[int(d)] for d in fraction)
    return f" {said} "


_MARKS = " \n.,;:?!-–—…'\"()‘’“”„«»\u200c\u200d"


def phonemize(sentence):
    sentence = re.sub(r"(?<=\d)\s?%", " प्रतिशतम् ", sentence)
    sentence = re.sub(r"(?<![\w-])[-−](?=\d)", " ऋणम् ", sentence)
    sentence = re.sub(r"(?<=\d):(?=\d)", " ", sentence)
    sentence = re.sub(r"\d+(?:,\d+)*(?:\.\d+)?", _number, sentence)
    sentence = re.sub("[()]", " , ", sentence).strip(" ,")  # text.py leaves out what is in brackets
    sentence = sentence.replace("+", " अधिकम् ").replace("=", " समम् ")
    # letters of other alphabets belong to another voice; text.py would give a sound of no letter for each word, and for each sign it lacks
    sentence = "".join(c if "\u0900" <= c <= "\u097f" and c != "\u0970" or c in _MARKS else " " for c in sentence)
    if not any(c.isalpha() for c in sentence):
        raise NothingToPronounce(sentence)
    phones = text.phonemize(sentence)
    return SimpleNamespace(ids=phones.ids, stress=phones.weight)


LETTERS = {"ा": "आ मात्रा", "ि": "इ मात्रा", "ी": "ई मात्रा", "ु": "उ मात्रा", "ू": "ऊ मात्रा", "ृ": "ऋ मात्रा", "ॄ": "ॠ मात्रा", "ॢ": "ऌ मात्रा",
           "े": "ए मात्रा", "ै": "ऐ मात्रा", "ो": "ओ मात्रा", "ौ": "औ मात्रा", "्": "हलन्तम्", "ं": "अनुस्वारः", "ः": "विसर्गः", "ँ": "चन्द्रबिन्दुः",
           "ऽ": "अवग्रहः", "।": "दण्डः", "॥": "द्विदण्डः"}
