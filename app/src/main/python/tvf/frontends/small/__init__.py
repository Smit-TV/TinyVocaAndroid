"""Tiny Voca Fast for Android: what the eight languages of small_tts (Factory Group) share, written for this app: the sounds its model knows,
and its inputs made from words. The text of each language is read by a front end the app has; here its sounds get the names of this model."""
import hashlib
import json
from types import SimpleNamespace

MARKS = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *MARKS, *(
    "p b t d k ɡ f v θ ð s z ʃ ʒ h m n ŋ l ɹ j w tʃ dʒ ɾ ʔ ə ɐ ɚ ᵻ ɪ i iː ɛ æ ʌ ɑː ɔ ɔː ʊ uː ɜː eɪ aɪ ɔɪ oʊ aʊ iə oː ɑːɹ ɔːɹ oːɹ ɪɹ ɛɹ ʊɹ aɪɚ aɪə əl n̩ "
    "r x ts tɕ dʑ ʎ ɲ a e o u r̩ ʁ ɥ y ø œ ɑ̃ ɔ̃ ɛ̃ œ̃ pʰ tʰ kʰ tsʰ tɕʰ ɕ ʈʂ ʈʂʰ ʂ ɻ ɤ ɨ ai ei au ou ia ie ua uo ye iou uei uai uə uŋ ç ʏ aː eː yː øː "
    "pʲ bʲ tʲ dʲ kʲ ɡʲ fʲ vʲ sʲ zʲ mʲ rʲ xʲ ʐ sˤ dˤ tˤ ðˤ q ħ ʕ ɣ").split())
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_FIRST = 5 + len(MARKS)


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def inputs(parts):
    """The model's inputs of `parts`: marks, and words as lists of (sound, level). None if there is no sound."""
    ids, stress = [1], [0]
    for part in parts:
        if isinstance(part, str):
            if ids[-1] != _ID[part]:
                ids.append(_ID[part])
                stress.append(0)
        elif part:
            if ids[-1] >= _FIRST:
                ids.append(3)
                stress.append(0)
            ids += [_ID[sound] for sound, _ in part]
            stress += [level for _, level in part]
    if not any(i >= _FIRST for i in ids):
        return None
    return SimpleNamespace(ids=ids + [2], stress=stress + [0])


def words(symbols, levels):
    """The marks and words of another front end's inputs."""
    parts, word = [], []
    for symbol, level in zip(symbols, levels):
        if symbol in MARKS or symbol[0] == "<":
            parts.append(word)
            word = []
            if symbol in MARKS:
                parts.append(symbol)
        else:
            word.append((symbol, level))
    return [part for part in [*parts, word] if part]


def renamed(phones, symbols, names, stressed=False):
    """Another front end's inputs (`phones`, whose ids are places in `symbols`) as those of this model. `names`: {sound: its sounds here};
    the others have the same name. `stressed`: this model knows the stress of the language."""
    parts = words([symbols[i] for i in phones.ids], phones.stress)
    return inputs([part if isinstance(part, str) else [(name, int(stressed and level == 1 and k == 0)) for sound, level in part
                                                       for k, name in enumerate(names.get(sound, (sound,)))] for part in parts])
