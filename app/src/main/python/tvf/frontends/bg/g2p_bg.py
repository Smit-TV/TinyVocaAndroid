"""Bulgarian letters + stress -> IPA (bgmtts2.1).

Changes against bgmtts2 0.4.8 (PLAN.md, user 2026-12-10 "добави всичко за да стане най-добре"):
  P0  one symbol per affricate: ч -> ʧ, ц -> ʦ, дж -> ʤ (also at a prefix: над-/под-/от- + ж, which speakers merge
      in 85 % of the audiobook cases, phon_check 2026-12-10); т+ш / т+с stay two symbols; -тск- / -тств- -> ʦ;
      дз stays d z (no ʣ)
  P2  several stressed vowels: the last one gets ˈ, the ones before it ˌ
  P3  place: s -> ʃ before ʃ ʧ, z -> ʒ before ʒ ʤ; clusters: s t n, s t l, ʃ t n -> no t; z d n, z d d -> no d;
      ʃ t t, s t t -> one t
  P4  no ʲ after ʒ ʃ ʧ ʤ; ѐ is a vowel
  P1  next_word: its OWN assimilated first sound decides the voicing at the end of this word (в сграда -> v zɡ...)
"""
from .symbols import PALATAL, PRIMARY, SECONDARY
VOWEL_LETTERS = set('аеиоуъюяѝѐ')
_VOWEL = {'а': 'a', 'е': 'ɛ', 'ѐ': 'ɛ', 'и': 'i', 'ѝ': 'i', 'о': 'ɔ', 'у': 'u', 'ъ': 'ɤ', 'ю': 'u', 'я': 'a'}
_CONS = {'б': 'b', 'в': 'v', 'г': 'ɡ', 'д': 'd', 'ж': 'ʒ', 'з': 'z', 'й': 'j', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'ф': 'f', 'х': 'x', 'ц': 'ʦ', 'ч': 'ʧ', 'ш': 'ʃ'}
_DIGRAPHS = {'дж': 'ʤ', 'дз': 'dz'}
_DEVOICE = {'b': 'p', 'd': 't', 'ɡ': 'k', 'v': 'f', 'z': 's', 'ʒ': 'ʃ', 'dz': 'ts', 'ʤ': 'ʧ'}
_VOICE = {v: k for k, v in _DEVOICE.items()}
_VOICE['ʦ'] = 'dz'
_VOICED_OBS = set(_DEVOICE)
_VOICELESS_OBS = set(_VOICE) | {'x'}
_OBSTRUENTS = _VOICED_OBS | _VOICELESS_OBS
_FRONT = {'ɛ', 'i'}
_HUSH = {'ʒ', 'ʃ', 'ʧ', 'ʤ'}


def vowel_count(word: str) -> int:
    return sum((ch in VOWEL_LETTERS for ch in word.lower()))


def _first_sound(word: str) -> str:
    """The first sound of a word as it is said (after its own voicing assimilation): '' for a vowel or a sonorant."""
    w = ''.join(ch for ch in word.lower() if ch in VOWEL_LETTERS or ch in _CONS or ch in 'щь')
    if not w:
        return ''
    try:
        segs = _segments(w, set(), False)
    except ValueError:
        return ''
    _assimilate(segs, '')
    s = segs[0]
    return s[0] if not s[1] and s[0] in _OBSTRUENTS else ''


def _segments(w: str, stressed_at: set, final_schwa: bool) -> list:
    n_vowels = vowel_count(w)
    segs: list[list] = []
    vi = 0
    i = 0
    while i < len(w):
        ch = w[i]
        if w[i:i + 2] in _DIGRAPHS:
            segs.append([_DIGRAPHS[w[i:i + 2]], False, False, False])
            i += 2
            continue
        if (ch == 'т' and (w.startswith('ск', i + 1) or w.startswith('ств', i + 1))      # -тски, -тство: ц
                and not w[:i + 1].endswith('от')):                                     # but от-скоча: t s
            segs.append(['ʦ', False, False, False])
            i += 2
            continue
        if ch in VOWEL_LETTERS:
            stressed = vi in stressed_at
            vi += 1
            if ch in 'юя':
                prev = segs[-1] if segs else None
                if prev is not None and (not prev[1]) and (prev[0] != 'j') and (i > 0) and (w[i - 1] != 'ь'):
                    if prev[0] not in _HUSH:
                        prev[2] = True
                else:
                    segs.append(['j', False, False, False])
            segs.append(['ɤ' if final_schwa and vi == n_vowels and (ch in 'ая') else _VOWEL[ch], True, False, stressed])
        elif ch == 'ь':
            if segs and (not segs[-1][1]):
                if segs[-1][0] not in _HUSH:
                    segs[-1][2] = True
            else:
                segs.append(['j', False, False, False])
        elif ch == 'щ':
            segs.append(['ʃ', False, False, False])
            segs.append(['t', False, False, False])
        elif ch in _CONS:
            segs.append([_CONS[ch], False, False, False])
        else:
            raise ValueError(f'unexpected character {ch!r} in Bulgarian word {w!r}')
        i += 1
    return segs


def _assimilate(segs: list, nxt) -> None:
    """voicing, right to left; nxt = first sound of the next word ('' = vowel/sonorant/none, None = pause)"""
    for s in reversed(segs):
        sym = s[0]
        if not s[1] and sym in _OBSTRUENTS:
            if nxt is None or nxt in _VOICELESS_OBS:
                sym = _DEVOICE.get(sym, sym)
            elif nxt in _VOICED_OBS and nxt != 'v':
                sym = _VOICE.get(sym, sym)
            s[0] = sym
        nxt = sym if not s[1] and sym in _OBSTRUENTS else ''


def _place_and_clusters(segs: list) -> list:
    for k in range(len(segs) - 1):                                   # P3.1 place
        a, b = segs[k], segs[k + 1]
        if not a[1] and not b[1] and not a[2]:
            if a[0] == 's' and b[0] in ('ʃ', 'ʧ'):
                a[0] = 'ʃ'
            elif a[0] == 'z' and b[0] in ('ʒ', 'ʤ'):
                a[0] = 'ʒ'
    out, k = [], 0
    while k < len(segs):                                             # P3.2 clusters
        s = segs[k]
        prev = out[-1][0] if out and not out[-1][1] else None
        nxt = segs[k + 1] if k + 1 < len(segs) else None
        if nxt is not None and not s[1] and not s[2] and not nxt[1]:
            if s[0] == 't' and prev in ('s', 'ʃ') and nxt[0] in ('n', 'l') and not (prev == 'ʃ' and nxt[0] == 'l'):
                k += 1
                continue
            if s[0] == 'd' and prev == 'z' and nxt[0] in ('n', 'd'):
                k += 1
                continue
            if s[0] == 't' and prev in ('s', 'ʃ') and nxt[0] == 't' and not nxt[2]:
                k += 1
                continue
        out.append(s)
        k += 1
    return out


def g2p_bg(word: str, stress_idx: int | list[int] | None, next_word: str | None=None, final_schwa: bool=False) -> str:
    w = word.lower()
    if stress_idx is None and 'ѝ' in w:
        stress_idx = [c for c in w if c in VOWEL_LETTERS].index('ѝ')
    n_vowels = vowel_count(w)
    stressed_at = set(stress_idx) if isinstance(stress_idx, list) else {stress_idx} - {None}
    if any((not 0 <= i < n_vowels for i in stressed_at)):
        raise ValueError(f'stress index {stress_idx} out of range for {word!r} ({n_vowels} vowels)')
    segs = _segments(w, stressed_at, final_schwa)
    nxt = None
    if next_word:
        nxt = _first_sound(next_word)
    _assimilate(segs, nxt)
    segs = _place_and_clusters(segs)
    last = max(stressed_at) if stressed_at else None
    out = []
    vi = -1
    for k, (sym, is_v, pal, stressed) in enumerate(segs):
        if is_v:
            vi += 1
            mark = ''
            if stressed:
                vowel_no = sum(1 for x in segs[:k + 1] if x[1]) - 1
                mark = PRIMARY if vowel_no == last else SECONDARY
            out.append(mark + sym)
            continue
        if sym == 'l' and (not pal):
            follow = segs[k + 1] if k + 1 < len(segs) else None
            if not (follow and follow[1] and (follow[0] in _FRONT)):
                sym = 'ɫ'
        out.append(sym + (PALATAL if pal else ''))
    return ''.join(out)
