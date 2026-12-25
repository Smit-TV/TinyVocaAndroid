"""Tiny Voca Fast for Android: what api.py needs of the voice of chibi-cn-tts, whose published text.py is next to this one. Its readings,
words by the phrases it knows, changes of tone and pauses are used as they are. The word splitter, which it takes from jieba, and numbers,
signs and Latin letters in characters are those of another Chinese voice (../zh); the reading model it can do without is left out."""
import hashlib
import json
from types import SimpleNamespace

from tvf import frontends

from . import text
from .text import SYMBOLS

_LONGEST = max(map(len, text._POLYPHONE_PHRASES))
_KNOWN = frozenset(text._POLYPHONE_PHRASES) | frozenset(text._NON_ERHUA_WORDS)


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


class _Words:
    @staticmethod
    def lcut(clause):
        """The words of a clause; those that text.py teaches jieba stay whole."""
        words, out, i = [w for w in frontends.load("zh").words.cut(clause) if w], [], 0
        while i < len(words):
            joined, best, size = "", words[i], 1
            for n, word in enumerate(words[i:i + _LONGEST], 1):
                joined += word
                if len(joined) > _LONGEST:
                    break
                if n > 1 and joined in _KNOWN:
                    best, size = joined, n
            out.append(best)
            i += size
        return out


_reader = None


def _read(said):
    global _reader
    if _reader is None:
        import pypinyin
        _reader = object.__new__(text.MandarinFrontend)
        _reader._jieba, _reader._pypinyin, _reader._g2pw = _Words, pypinyin, None
    return _reader.read(said)


def phonemize(sentence):
    try:
        said = frontends.load("zh").in_characters(sentence).replace(" ", "")
        said = frontends.load("zh_al").tranditional_to_simplified(said)
        reading = _read(said)
    except (text.NothingToRead, frontends.load("zh").NothingToPronounce) as error:
        raise NothingToPronounce(sentence) from error
    _, ids, tones = text.model_input(reading.symbols, reading.pitch)
    return SimpleNamespace(ids=ids, stress=tones)
