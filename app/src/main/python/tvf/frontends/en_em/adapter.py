"""Tiny Voca Fast for Android: British English for the voice Emma of aula-voice, which learned from Kokoro. Words as ../en_au; the sounds
are those of misaki's British English (Apache-2.0), which Kokoro reads: here eSpeak NG's, changed as misaki does it for a word it has not."""
import re

from tvf import frontends
from tvf.frontends import aula
from tvf.frontends.aula import NothingToPronounce, SYMBOLS  # noqa: F401

_george = frontends.load("en_au")
use_english = _george.use_english
_SOUND = {"aɪ": "I", "aʊ": "W", "dʒ": "ʤ", "eɪ": "A", "tʃ": "ʧ", "ɔɪ": "Y", "əl": "ᵊl", "ɚ": "əɹ", "r": "ɹ", "x": "k", "ç": "k", "ɐ": "ə", "ɬ": "l", "ʔ": "t", "eə": "ɛː",
          "iə": "ɪə", "əʊ": "Q", "aɪə": "Iə", "aʊə": "Wə", "n̩": "ᵊn", "æ": "a", "ᵻ": "ɪ", "ʲ": "", "e": "A", "oː": "ɔː"}
_LETTERS = (("eɪ", "A"), ("aɪ", "I"), ("aʊ", "W"), ("ɔɪ", "Y"), ("əʊ", "Q"), ("ɛə", "ɛː"), ("æ", "a"))
_WEAK = {"the": "ðə", "a": "ɐ", "an": "ɐn", "to": "tə", "i": "I"}


def frontend_fingerprint():
    return aula.fingerprint("misaki-en-gb")


def _kokoro(said):
    """George's symbols in Kokoro's."""
    for old, new in _LETTERS:
        said = said.replace(old, new)
    return said


def _word(word, how, weak, phones):
    if how != "word":
        return _kokoro(_george.spelled(word) if how == "letters" else _george._given(phones))
    if weak and word in _WEAK:
        return _WEAK[word]
    said = _george.alike(word, phones) or _george._OWN.get(word) if phones else _george._OWN.get(word)
    if said:
        said = _kokoro(said)
    else:
        said = "".join(stress + _SOUND.get(sound, sound) for sound, stress in _george.segments(word))
        if not weak and "ˈ" not in said:
            said = said.replace("ˌ", "ˈ", 1) if "ˌ" in said else re.sub("[AIQWYaiuɑɒɔəɛɜɪʊʌ]", lambda m: "ˈ" + m.group(0), said, count=1)
        said = re.sub("(?<=[^ˈˌ])ɪ(z?)$", r"i\1", said) if re.search("[^ae](y|ies|ie)$", word) and len(word) > 3 else said
    return said.replace("ˈ", "") if weak else said


def phonemize(text):
    parts = []
    for mark, value in _george.clauses(text):
        if mark:
            parts.append((True, value))
            continue
        words = [_word(*word) for word in value]
        for i, said in enumerate(words[:-1]):
            if said in ("ðə", "tə") and re.match("[ˈˌ]?[AIQWYaiuɑɐɒɔəɛɜɪʊʌ]", words[i + 1]):
                words[i] = {"ðə": "ði", "tə": "tʊ"}[said]
        parts += [(False, said) for said in words if said]
    return aula.tokens(parts)


def spell(character):
    name = _george._LETTERS.get(character.lower())
    return name and aula.tokens([(False, _kokoro(name)), (True, ".")])
