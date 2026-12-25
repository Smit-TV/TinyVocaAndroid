"""Tiny Voca Fast for Android: British English for the voice George of aula-voice. The text is read as for the other English voices
(dizione, with all settings), which also says which words are weak and how "read" or "live" is meant; the sounds of a word are those of
eSpeak NG's British voice, in the symbols of ../aula/symbols.py. For ../en_em too."""
import functools
import re

from tvf.frontends import aula, espeakcli
from tvf.frontends.aula import NothingToPronounce, SYMBOLS, symbols  # noqa: F401

_english, _expand = None, True
#: weak words, as aula-voice's own test texts have them
_WEAK = dict(pair.split("=") for pair in """the=ðə a=ə an=ən and=ənd of=əv to=tə for=fə from=fɹəm at=ət as=əz that=ðət than=ðən but=bət can=kən must=məst
does=dəz them=ðəm was=wəz were=wə are=ɑː am=əm us=əs his=hɪz her=hɜː he=hi she=ʃi we=wi me=mi be=bi you=ju your=jɔː my=maɪ i=aɪ by=baɪ do=du
is=ɪz it=ɪt its=ɪts in=ɪn on=ɒn with=wɪð if=ɪf or=ɔː has=hˈæz have=hˈæv had=hˈæd this=ðˈɪs these=ðˈiːz those=ðˈəʊz did=dɪd get=ɡˈɛt got=ɡˈɒt what=wˈɒt goes=ɡˈəʊz gets=ɡˈɛts will=wɪl would=wʊd could=kʊd should=ʃʊd there=ðɛə their=ðɛə they=ðeɪ
him=hɪm our=aʊə some=səm been=bɪn shall=ʃəl nor=nɔː which=wɪʧ when=wɛn where=wɛə""".split())
#: words eSpeak NG says otherwise than most of Britain
_OWN = {"one": "wˈʌn", "one's": "wˈʌnz", "ones": "wˈʌnz", "once": "wˈʌns", "into": "ˈɪntə", "our": "ˈaʊə", "does": "dˈʌz", "wasn't": "wˈɒzənt"}
#: weak inside a sentence, also where dizione gives them half a stress
_LIGHT = frozenset("on but which where our does me".split())
_LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", """ˈeɪ bˈiː sˈiː dˈiː ˈiː ˈɛf ʤˈiː ˈeɪʧ ˈaɪ ʤˈeɪ kˈeɪ ˈɛl ˈɛm ˈɛn ˈəʊ pˈiː kjˈuː ˈɑː ˈɛs tˈiː jˈuː vˈiː
dˈʌbəljˌuː ˈɛks wˈaɪ zˈɛd""".split()))
#: words written alike: the vowel dizione chose for one, and its British sounds
_ALIKE = {
    "read": {"ɛ": "ɹˈɛd", "iː": "ɹˈiːd"}, "lead": {"ɛ": "lˈɛd", "iː": "lˈiːd"}, "live": {"aɪ": "lˈaɪv", "ɪ": "lˈɪv"},
    "lives": {"aɪ": "lˈaɪvz", "ɪ": "lˈɪvz"}, "tear": {"ɛɹ": "tˈɛə", "ɪɹ": "tˈɪə"}, "tears": {"ɛɹ": "tˈɛəz", "ɪɹ": "tˈɪəz"},
    "wind": {"aɪ": "wˈaɪnd", "ɪ": "wˈɪnd"}, "winds": {"aɪ": "wˈaɪndz", "ɪ": "wˈɪndz"}, "bow": {"aʊ": "bˈaʊ", "oʊ": "bˈəʊ"},
    "row": {"aʊ": "ɹˈaʊ", "oʊ": "ɹˈəʊ"}, "bass": {"eɪ": "bˈeɪs", "æ": "bˈæs"}, "wound": {"uː": "wˈuːnd", "aʊ": "wˈaʊnd"},
    "minute": {"ɪ": "mˈɪnɪt", "uː": "maɪnjˈuːt"},
}
#: the same, where the last consonant tells ("close the door", "a close call")
_ALIKE_END = {"close": {"z": "klˈəʊz", "s": "klˈəʊs"}, "use": {"z": "jˈuːz", "s": "jˈuːs"}, "house": {"z": "hˈaʊz", "s": "hˈaʊs"},
              "excuse": {"z": "ɪkskjˈuːz", "s": "ɪkskjˈuːs"}, "abuse": {"z": "əbjˈuːz", "s": "əbjˈuːs"}}
#: the same, where the stress tells: on the first syllable (a noun), on a later one (a verb)
_ALIKE_STRESS = {word: (first, second) for word, first, second in (line.split() for line in """
record ɹˈɛkɔːd ɹɪkˈɔːd|records ɹˈɛkɔːdz ɹɪkˈɔːdz|object ˈɒbʤɛkt əbʤˈɛkt|objects ˈɒbʤɛkts əbʤˈɛkts|content kˈɒntɛnt kəntˈɛnt|desert dˈɛzət dɪzˈɜːt
increase ˈɪnkɹˌiːs ɪnkɹˈiːs|decrease dˈiːkɹˌiːs dɪkɹˈiːs|present pɹˈɛzənt pɹɪzˈɛnt|presents pɹˈɛzənts pɹɪzˈɛnts|project pɹˈɒʤɛkt pɹəʤˈɛkt
projects pɹˈɒʤɛkts pɹəʤˈɛkts|subject sˈʌbʤɪkt səbʤˈɛkt|conduct kˈɒndʌkt kəndˈʌkt|conflict kˈɒnflɪkt kənflˈɪkt|contract kˈɒntɹækt kəntɹˈækt
contrast kˈɒntɹɑːst kəntɹˈɑːst|convict kˈɒnvɪkt kənvˈɪkt|export ˈɛkspˌɔːt ɪkspˈɔːt|exports ˈɛkspˌɔːts ɪkspˈɔːts|import ˈɪmpˌɔːt ɪmpˈɔːt
imports ˈɪmpˌɔːts ɪmpˈɔːts|insult ˈɪnsʌlt ɪnsˈʌlt|permit pˈɜːmɪt pəmˈɪt|permits pˈɜːmɪts pəmˈɪts|produce pɹˈɒdjuːs pɹəʤˈuːs|progress pɹˈəʊɡɹɛs pɹəɡɹˈɛs
rebel ɹˈɛbəl ɹɪbˈɛl|refuse ɹˈɛfjuːs ɹɪfjˈuːz|suspect sˈʌspɛkt səspˈɛkt|update ˈʌpdˌeɪt ʌpdˈeɪt|updates ˈʌpdˌeɪts ʌpdˈeɪts|upset ˈʌpsɛt ʌpsˈɛt
extract ˈɛkstɹˌækt ɪkstɹˈækt|invalid ˈɪnvəlɪd ɪnvˈælɪd""".replace("\n", "|").split("|") if line)}
_ATE = re.compile("^(estimat|separat|duplicat|moderat|graduat|advocat|associat|delegat|deliberat|elaborat|alternat|approximat|articulat|coordinat|predicat)e$")
#: American sounds of dizione, for what is not in letters: "psst", "mhm", a pronunciation given in the text
_BRITISH = {"ɾ": "t", "ʔ": "t", "ɐ": "ə", "ɚ": "ə", "ᵻ": "ɪ", "ɑː": "ɒ", "ɔ": "ɔː", "oʊ": "əʊ", "iə": "ɪə", "oː": "ɔː", "ɑːɹ": "ɑː", "ɔːɹ": "ɔː", "oːɹ": "ɔː",
            "ɪɹ": "ɪə", "ɛɹ": "ɛə", "ʊɹ": "ʊə", "aɪɚ": "aɪə", "aɪə": "aɪə", "n̩": "ən", "tʃ": "ʧ", "dʒ": "ʤ"}
_VOWEL = re.compile("[" + symbols.VOWELS + "]")
_SPELLED = re.compile("[b-df-hj-np-tv-xz]{2,}")


def use_english(frontend):
    global _english
    _english = frontend._phonemizer


def expand(on):
    global _expand
    _expand = on


def frontend_fingerprint():
    return aula.fingerprint("aula-en")


@functools.lru_cache(maxsize=20000)
def segments(word):
    """eSpeak NG's British sounds of a word: [[sound, stress mark or ""], ...]."""
    out = []
    for unit in re.sub(r"\([a-z-]+\)", "", espeakcli.ipa(word, "en-gb-x-rp")).replace(" ", "_").split("_"):
        sound = unit.strip("ˈˌ")
        if sound:
            out.append((sound, "ˈ" if "ˈ" in unit else "ˌ" if "ˌ" in unit else ""))
    return tuple(out)


def _one_main(said):
    """The last main stress of a word is the main one."""
    return re.sub("ˈ(?=.*ˈ)", "ˌ", said)


def spelled(letters):
    more = letters.endswith("'s")
    return _one_main("".join(_LETTERS.get(c, "") for c in (letters[:-2] if more else letters))) + ("z" if more else "")


@functools.lru_cache(maxsize=20000)
def dictionary(word):
    """The sounds of a word said by itself."""
    if word in _OWN:
        return _OWN[word]
    said = "".join(stress + ("ə" if sound == "ɐ" and not stress else sound) for sound, stress in segments(word))
    if re.search("[^aeiou]ies$", word):
        said = re.sub("ɪz$", "iz", said)
    if _VOWEL.search(said) and "ˈ" not in said:  # "it", "a": eSpeak NG leaves them weak
        said = said.replace("ˌ", "ˈ", 1) if "ˌ" in said else _VOWEL.sub(lambda m: "ˈ" + m.group(0), said, count=1)
    return symbols.normalize_ipa(f"/{_one_main(said)}/") or "".join(c for c in symbols.place_stress(said) if c in symbols.SOUNDS)


def _given(phones):
    return "".join(("ˈ" if stress == 1 else "ˌ" if stress == 2 else "") + _BRITISH.get(sound, sound) for sound, stress in phones)


def alike(word, phones):
    """The British sounds of a word written like another one, by the reading dizione chose, or None."""
    stressed = next((sound for sound, stress in phones if stress == 1), "")
    if word in _ALIKE:
        return _ALIKE[word].get(stressed)
    if word in _ALIKE_END:
        return _ALIKE_END[word].get(phones[-1][0])
    vowels = [stress for sound, stress in phones if _VOWEL.search(sound)]
    if word in _ALIKE_STRESS and 1 in vowels:
        return _ALIKE_STRESS[word][vowels.index(1) > 0]
    if _ATE.match(word):
        full = dictionary(word)
        return re.sub("ˌ?eɪt$", "ət" if phones[-2][0] != "eɪ" else "ˌeɪt", full) if "eɪt" in full else None
    return None


def clauses(text):
    """[(is a mark, mark or [(word, how to say it, weak, its phones)])] of a sentence: how is "word", "letters" or "given"."""
    if not _expand:  # as api.py does it for the other English voices
        text = re.sub(r"\b[Nn]/[Aa]\b", "N A", text)
    for kind, value in _english.analyse(text):
        if kind == "punct":
            yield True, value
            continue
        words = []
        for place, unit in enumerate(value):
            weak = not any(stress for _, stress in unit.phones) or unit.word in _LIGHT and place + 1 < len(value)
            said = [word for word in unit.word.split(" ") if word]
            for word in said:
                how = "word"
                if unit.source == "letters" or unit.source == "model" and _SPELLED.fullmatch(word):
                    how = "letters"
                elif _english.dictionary is not None and (_english.prefer or unit.source == "model") and _english._extra(word):
                    how = "given"  # a word of the user's own dictionary
                elif unit.source == "inline" or not re.search("[aeiouy]", word) and len(word) > 1:
                    how = "given"
                words.append((word, how, weak, unit.phones if len(said) == 1 else ()))
        yield False, words


def _word(word, how, weak, phones):
    if how == "letters":
        return spelled(word)
    if how == "given":
        return _given(phones)
    if weak and word in _WEAK:
        return _WEAK[word]
    said = alike(word, phones) if phones else None
    said = said or dictionary(word)
    return said.replace("ˈ", "") if weak and symbols.syllables(said) == 1 else said


def _joined(words):
    """"the" and "to" before a vowel."""
    for i, said in enumerate(words[:-1]):
        if said in ("ðə", "tə", "ˈɪntə") and _VOWEL.match(words[i + 1].lstrip("ˈˌ")):
            words[i] = {"ðə": "ði", "tə": "tu", "ˈɪntə": "ˈɪntu"}[said]
    return words


def phonemize(text):
    parts = []
    for mark, value in clauses(text):
        parts += [(True, value)] if mark else [(False, said) for said in _joined([_word(*word) for word in value]) if said]
    return aula.tokens(parts)


def spell(character):
    name = _LETTERS.get(character.lower())
    return name and aula.tokens([(False, name), (True, ".")])
