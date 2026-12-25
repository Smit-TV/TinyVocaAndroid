"""Text -> IPA symbols (Bulgarian G2P, stress marks, Latin words)."""
import functools
import random
import re
import unicodedata
from typing import Callable
from .g2p_bg import VOWEL_LETTERS, g2p_bg, vowel_count
from .g2p_en import g2p_en_batch
from .symbols import PRIMARY, PUNCTUATION, SYMBOL_TO_ID, tokenize
StressFn = Callable[[str], int | None]
ACUTE, GRAVE = ('́', '̀')
NO_STRESS = '̱'
_PUNCT_MAP = {'„': '"', '“': '"', '”': '"', '«': '"', '»': '"', '‘': "'", '’': "'", '–': '—', '‐': '-', '‑': '-'}
_DECOMPOSE = {'ѝ': 'и' + GRAVE, 'Ѝ': 'И' + GRAVE, 'ѐ': 'е' + GRAVE, 'Ѐ': 'Е' + GRAVE}
_TOKEN_RE = re.compile("(?P<en_tag>\\[en\\](?P<en_body>.*?)\\[/en\\])|(?P<bg>[+Ѐ-ӿ][+Ѐ-ӿ̱̀́]*)|(?P<en>[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ̀-ͯ]*(?:['’][A-Za-z]+)*)|(?P<num>\\d+)|(?P<space>\\s+)|(?P<other>.)", re.IGNORECASE | re.DOTALL)
SCHWA_FINAL = True

@functools.lru_cache(maxsize=1)
def _schwa_final_words() -> frozenset:
    from .stress_dict import DATA  # Tiny Voca Fast for Android: the voice package has the files
    path = DATA / 'schwa_final.txt'
    return frozenset(path.read_text(encoding='utf-8').split())
_COUNT_WORDS = frozenset('един една едно два две три четири пет шест седем осем девет десет единайсет дванайсет тринайсет четиринайсет петнайсет шестнайсет седемнайсет осемнайсет деветнайсет двайсет трийсет четирсет педесет шейсет седемдесет осемдесет деведесет сто двеста триста стотин хиляда хиляди няколко колко толкова'.split())

def _final_schwa(word: str, idx: int | list[int] | None, n: int, prev: str | None=None) -> bool:
    if not (SCHWA_FINAL and (n == 1 or _stressed(idx, n - 1)) and (word in _schwa_final_words())):
        return False
    return not (prev in _COUNT_WORDS and word in _SHORT_ARTICLE)
NE_STRESS = True
_NE_BEFORE = frozenset('съм си е сме сте са само единствено толкова дотолкова много малко повече достатъчно прекалено съвсем напълно изцяло пълно особено точно просто чак така тук там сега днес вчера утре вече още винаги веднага отново често случайно лично силно направо далеч далече добре зле лошо всички всичко всеки всяка всяко един една едно едни друг друга друго други такъв такава такова такива някой някакъв нещо за на в във от с със по до при без към през след под над пред между срещу около заради според върху у че защото като както когато колкото където и аз той тя ние това този тази тези онзи онази онова онези мен мене теб тебе него нея нас вас тях'.split())
# bgmtts2.1 (PLAN P1a): monosyllables that stay unstressed; every other monosyllable gets ˈ
_CLITICS = frozenset('то ий и а но че да ще ли не бе ма де та пък се си ме те го я ги ни ви му им ми ти ѝ й съм е сме сте са в във с със на за от до по при без към през след под над пред у из щом'.split())
# bgmtts2.1 (PLAN P1): prepositions whose last consonant follows the first sound of the next word
_SANDHI_PREPS = frozenset(('в', 'с', 'във', 'със', 'под', 'над', 'пред', 'след', 'без', 'през', 'из', 'от', 'зад'))


@functools.lru_cache(maxsize=1)
def _multi_table() -> dict:
    """forms with 2-3 stresses: form -> [[vowel idx, ...], ...] (last index = the primary stress)"""
    from .stress_dict import DATA  # Tiny Voca Fast for Android: the voice package has the files
    path = DATA / 'multi_stress.tsv'
    out = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            w, alts = line.split('\t')
            out[w] = [[int(x) for x in a.split('+')] for a in alts.split(';')]
    return out


def _multi(word: str, idx):
    """one primary stress -> all stresses of the form when the dictionary has it with that primary"""
    if isinstance(idx, int):
        for alt in _multi_table().get(word.replace('ѝ', 'и').replace('ѐ', 'е'), ()):
            if alt[-1] == idx:
                return list(alt)
    return idx
_LETTER_NAMES = frozenset('а бе ве ге де е же зе и й ка ле ме не о пе ре се те у фе ха це че ше ще ъ ю я'.split())

def _ne_stressed(items: list, k: int) -> bool:
    if not NE_STRESS or k + 2 >= len(items) or items[k + 1] != ('space', ' ') or (items[k + 2][0] != 'bg'):
        return False
    raw = items[k + 2][1]
    w = _bare(raw)
    if w != raw.replace(NO_STRESS, '').lower() and vowel_count(w) == 1:
        return False
    if w in ('и', 'у') and k + 4 < len(items) and (items[k + 3] == ('space', ' ')) and (items[k + 4][0] == 'bg') and (_bare(items[k + 4][1]) in _LETTER_NAMES):
        return False
    return w in _NE_BEFORE or (w in ('по', 'най') and k + 3 < len(items) and (items[k + 3] == ('punct', '-')))

class _FixedStress:

    def lookup(self, word: str) -> int | None:
        from .num_stress import NUM_STRESS
        from .stress_dict import normalize, vowel_count
        w = normalize(word)
        return NUM_STRESS.get(w, 0 if vowel_count(w) == 1 else None)

def _default_backends():
    return (_FixedStress(), None, None)

def default_stress_fn(word: str) -> int | None:
    lex, pred, name = _default_backends()
    idx = lex.lookup(word) if lex is not None else None
    if idx is None and name is not None and name.is_name(word):
        r = name.predict(word)
        idx = r[0] if r else None
    if idx is None and pred is not None:
        idx = pred(word)
    return idx

def parse_stress_marks(word: str) -> tuple[str, int | list[int] | None]:
    plain: list[str] = []
    marks: set[int] = set()
    pending_plus = False
    n_vowels = 0
    none = False
    for ch in word:
        if ch == '+':
            if pending_plus:
                raise ValueError(f"two '+' in a row in {word!r}")
            pending_plus = True
        elif ch == NO_STRESS:
            none = True
        elif ch in (ACUTE, GRAVE):
            if not plain or plain[-1].lower() not in VOWEL_LETTERS:
                prev = plain[-1] if plain else 'start of word'
                raise ValueError(f'stress mark after non-vowel {prev!r} in {word!r}')
            marks.add(n_vowels - 1)
        else:
            is_vowel = ch.lower() in VOWEL_LETTERS
            if pending_plus:
                if not is_vowel:
                    raise ValueError(f"'+' must precede a vowel, found {ch!r} in {word!r}")
                marks.add(n_vowels)
                pending_plus = False
            plain.append(ch)
            n_vowels += is_vowel
    if pending_plus:
        raise ValueError(f"'+' must precede a vowel, found end of word in {word!r}")
    if len(marks) > 1:
        return (''.join(plain), sorted(marks))
    if marks:
        return (''.join(plain), marks.pop())
    return (''.join(plain), [] if none else None)

def _stressed(idx: int | list[int] | None, i: int) -> bool:
    return i in idx if isinstance(idx, list) else idx == i
_ONES = ['нула', 'едно', 'две', 'три', 'четири', 'пет', 'шест', 'седем', 'осем', 'девет']
_TEENS = ['десет', 'единайсет', 'дванайсет', 'тринайсет', 'четиринайсет', 'петнайсет', 'шестнайсет', 'седемнайсет', 'осемнайсет', 'деветнайсет']
_TENS = ['', '', 'двайсет', 'трийсет', 'четирсет', 'педесет', 'шейсет', 'седемдесет', 'осемдесет', 'деведесет']
_HUNDREDS = ['', 'сто', 'двеста', 'триста', 'четри стотин', 'пет стотин', 'шест стотин', 'седем стотин', 'осем стотин', 'девет стотин']

def number_to_bg(n: int) -> str:
    if n < 0 or n > 9999:
        return ' '.join((_ONES[int(d)] for d in str(n)))
    if n == 0:
        return _ONES[0]
    th, rest = divmod(n, 1000)
    h, rest = divmod(rest, 100)
    t, u = divmod(rest, 10)
    parts = []
    if th:
        parts.append('хиляда' if th == 1 else f'{_ONES[th]} хиляди')
    if h:
        parts.append(_HUNDREDS[h])
    if t == 1:
        parts.append(_TEENS[u])
    else:
        if t:
            parts.append(_TENS[t])
        if u:
            parts.append(_ONES[u])
    if len(parts) > 1:
        parts.insert(-1, 'и')
    return ' '.join(parts)

def _normalize(text: str) -> str:
    from .normalize import expand
    text = expand(unicodedata.normalize('NFC', text))
    for k, v in _DECOMPOSE.items():
        text = text.replace(k, v)
    return text

def _items(text: str, en_mode: bool=False) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    for m in _TOKEN_RE.finditer(text):
        kind = m.lastgroup
        if kind == 'en_tag' and (not en_mode):
            items.extend(_items(m.group('en_body'), en_mode=True))
        elif en_mode and kind in ('bg', 'en', 'num'):
            items.append(('en', m.group().replace(NO_STRESS, '')))
        elif kind == 'num':
            items.extend(_items(number_to_bg(int(m.group()))))
        elif kind == 'space':
            items.append(('space', ' '))
        elif kind == 'bg':
            items.append((kind, m.group()))
        elif kind == 'en':
            items.append((kind, m.group().replace(NO_STRESS, '')))
        else:
            ch = _PUNCT_MAP.get(m.group(), m.group())
            items.append(('punct', ch) if ch in PUNCTUATION and ch != ' ' else ('space', ' '))
    return items
_MARK = {'acute': ACUTE, 'grave': GRAVE}

def _mark_word(word: str, idx: int | list[int] | None, mark: str) -> str:
    if idx is None or mark == 'none':
        return word
    out, k = ([], -1)
    for ch in word:
        if ch.lower() in VOWEL_LETTERS:
            k += 1
            if _stressed(idx, k):
                m = _MARK[mark] if mark != 'plus' else ''
                if mark == 'grave' and word.lower() == 'и':
                    m = _MARK['acute']        # a stressed "и" alone: acute, never "ѝ" (that is the unstressed pronoun)
                out.append('+' + ch if mark == 'plus' else ch + m)
                continue
        out.append(ch)
    return ''.join(out)
CONTEXT_STRESS = True
_NO_STRESS = frozenset(('според', 'като', 'ала'))
_AFTER_TE = frozenset('се са си го я ги му им ни ви ми ти ще не бяха били биха'.split())
_NOT_COUNTED = frozenset('и милион милиона милиард милиарда трилион трилиона'.split())
_NUMBER_WORDS = _COUNT_WORDS - frozenset('един една едно колко толкова'.split()) | frozenset('двама трима четирима петима шестима двата двете трите четирите петте шестте седемте осемте деветте десетте'.split())
_SHORT_ARTICLE = frozenset('бега беса бика бита брега века вида вика вира вкуса врага вълка върха глада гласа глъча гнева гнета града греха грима гърба гърка гърма деня дзена дима дола дома дроба духа дъба дъжда дълга дъха ека звука звъна зида зоосвета зъба класа кръга леда лова лъва лъха лъча меда меха мига мира мраза мъжа мъха носа плата плача плета плода полугласа полуденя полукръга праха радиочаса реда ръба света сина слуха смеха снега срама стиха страха студа съда съня тила тима типа тора труда трудоденя трудочаса трупа търга ума хлада цвета цвика часа чина човекоденя човекочаса чука шума яда'.split())
_COUNT_STEM = frozenset((w for w in _SHORT_ARTICLE if vowel_count(w) == 2)) - {'часа'}
_ARTICLE_END = frozenset(('сина',))
_SHORT_WORDS = frozenset('се си ме те го я ги ни ви му им ми ти не'.split())

def _schwa_held_words() -> frozenset:
    from .stress_dict import DATA  # Tiny Voca Fast for Android: the voice package has the files
    path = DATA / 'schwa_held.txt'
    return frozenset(path.read_text(encoding='utf-8').split())

def _bare(tok: str) -> str:
    return tok.replace('+', '').replace(ACUTE, '').replace(GRAVE, '').replace(NO_STRESS, '').lower()

def _near(items: list, k: int, step: int) -> str | None:
    j = k + 2 * step
    if 0 <= j < len(items) and items[k + step] == ('space', ' ') and (items[j][0] == 'bg'):
        return items[j][1]
    return None

def _spelled(items: list, k: int) -> bool:
    while True:
        raw = _near(items, k, 1)
        if raw is None or _bare(raw) not in _LETTER_NAMES:
            return False
        if _bare(raw) != raw.replace(NO_STRESS, '').lower():
            return True
        k += 2

def _context_stress(word: str, idx: int | None, n: int, items: list, k: int) -> int | None:
    if not CONTEXT_STRESS:
        return idx
    if word in _NO_STRESS:
        return None
    nxt, prev = (_near(items, k, 1), _near(items, k, -1))
    nxt, prev = (nxt and _bare(nxt), prev and _bare(prev))
    if n == 1:
        if idx is None and word == 'след' and (nxt == 'като'):
            return 0
        if idx is None and word == 'сто' and nxt and vowel_count(nxt) and (nxt not in _COUNT_WORDS) and (nxt not in _NOT_COUNTED):
            return 0
        if idx is None and word == 'те' and (nxt in _AFTER_TE) and (not _spelled(items, k)):
            return 0
        return idx
    if word.endswith('та') and word[-3:-2] not in VOWEL_LETTERS and (not word.endswith('раста')) and (word in _schwa_final_words()):
        return n - 1
    if word in _COUNT_STEM and prev in _NUMBER_WORDS:
        return 0
    if word in _ARTICLE_END and prev not in _NUMBER_WORDS:
        return n - 1
    return idx

def _held_schwa(word: str, idx: int | None, n: int, items: list, k: int) -> bool:
    if not (CONTEXT_STRESS and (n == 1 or _stressed(idx, n - 1)) and (word in _schwa_held_words())):
        return False
    for _ in range(4):
        raw = _near(items, k, -1)
        w = raw and _bare(raw)
        if w in ('ще', 'да'):
            return True
        if w not in _SHORT_WORDS:
            return False
        k -= 2
    return False

def _convert(text: str, stress_fn: StressFn, dropout: float=0.0, rng=None, out: str='ipa', mark: str='acute', keep_none: bool=False) -> str:
    items = _items(_normalize(text))
    chunks: list[list[str]] = []
    plan: list[tuple[str, object]] = []
    k = 0
    while k < len(items):
        kind, val = items[k]
        if kind == 'en':
            words = [val]
            j = k + 1
            while j + 1 < len(items) and items[j][0] == 'space' and (items[j + 1][0] == 'en'):
                words.append(items[j + 1][1])
                j += 2
            plan.append(('en', len(chunks)))
            chunks.append(words)
            k = j
            continue
        if kind == 'bg':
            raw = val
            try:
                plain, idx = parse_stress_marks(raw)
            except ValueError:
                plain, idx = (raw.replace('+', '').replace(ACUTE, '').replace(GRAVE, '').replace(NO_STRESS, ''), None)
            manual = idx is not None
            none = idx == []
            if none:
                idx = None
            word = plain.lower()
            n = vowel_count(word)
            nxt = items[k + 1] if k + 1 < len(items) else None
            nxt2 = items[k + 2] if k + 2 < len(items) else None
            if manual:
                pass
            elif idx is None and n > 1:
                idx = stress_fn(plain)
                if idx is not None and (not 0 <= idx < n):
                    idx = None
                if idx is not None and dropout and ((rng or random).random() < dropout):
                    idx = None
            elif idx is None and word in ('по', 'най') and (nxt == ('punct', '-')) and nxt2 and (nxt2[0] == 'bg'):
                idx = 0
            elif idx is None and word == 'не' and _ne_stressed(items, k):
                idx = 0
            ctx = False
            if not manual:
                none = CONTEXT_STRESS and word in _NO_STRESS
                before = idx
                idx = _context_stress(word, idx, n, items, k)
                ctx = before is None and idx is not None
            pron = any(c in raw for c in ('ѝ', 'Ѝ', 'и\u0300', 'И\u0300'))
            if n == 1 and word == 'и' and (pron or not (manual or ctx)):
                idx = None                              # ѝ = the unstressed pronoun, "и" = the conjunction (P1a); a stress
                                                        # on a plain "и" (an acronym's last letter "АИ-то", or и́ by hand) stays
            elif n == 1 and idx is None and not none and word not in _CLITICS:
                idx = 0                                 # full monosyllable: stressed (P1a)
            idx = _multi(word, idx)                     # 2-3 stresses from the dictionary (P2)
            following = None
            if (n == 0 or word in _SANDHI_PREPS) and nxt == ('space', ' ') and nxt2 and (nxt2[0] == 'bg'):
                following = nxt2[1].replace('+', '').replace(ACUTE, '').replace(GRAVE, '').replace(NO_STRESS, '')
            if out == 'text':
                plan.append(('text', _mark_word(plain, idx, mark) + (NO_STRESS if keep_none and none else '')))
            else:
                prev = None
                if k >= 2 and items[k - 1] == ('space', ' ') and (items[k - 2][0] == 'bg'):
                    prev = _bare(items[k - 2][1])
                plan.append(('text', g2p_bg(word, idx, following, _final_schwa(word, idx, n, prev) or _held_schwa(word, idx, n, items, k))))
        else:
            plan.append(('text', val))
        k += 1
    if out == 'text':
        res = ''.join((' '.join(chunks[v]) if kind == 'en' else v for kind, v in plan))
        return unicodedata.normalize('NFC', ' '.join(res.split()))
    en_ipa = g2p_en_batch([' '.join(c) for c in chunks])
    out = ''.join((en_ipa[v] if kind == 'en' else v for kind, v in plan))
    return ' '.join(out.split())

def text_to_ipa(text: str, stress_fn: StressFn | None=None) -> str:
    return _convert(text, stress_fn or default_stress_fn)

def normalize_text(text: str, stress: bool=True, mark: str='acute', stress_fn: StressFn | None=None, keep_none: bool=False) -> str:
    if mark not in ('acute', 'grave', 'plus', 'none'):
        raise ValueError(f'mark must be acute/grave/plus/none, not {mark!r}')
    fn = stress_fn or default_stress_fn if stress else lambda w: None
    return _convert(text, fn, out='text', mark=mark if stress else 'none', keep_none=keep_none)

def text_to_ids(text: str, stress_fn: StressFn | None=None) -> list[int]:
    return [SYMBOL_TO_ID[s] for s in tokenize(text_to_ipa(text, stress_fn))]

def annotate_training_text(text: str, lexicon=None, dropout: float=0.0, rng: random.Random | None=None) -> str:
    if lexicon is None:
        lexicon = _default_backends()[0]
    fn: StressFn = lexicon.lookup if lexicon is not None else lambda w: None
    return _convert(text, fn, dropout=dropout, rng=rng)
