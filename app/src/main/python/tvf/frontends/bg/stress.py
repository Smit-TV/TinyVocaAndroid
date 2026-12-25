"""Stress marking: the neural stress model (ONNX) for every word; manual marks win."""
import re
import unicodedata
from .text import normalize_text
from .num_stress import NUM_STRESS
GRAVE, MARKS, NONE = (chr(768), chr(768) + chr(769), chr(817))
TOK = re.compile('[а-яА-Я' + chr(1117) + chr(1037) + chr(1104) + chr(1024) + MARKS + NONE + ']+')
VOW = 'аеиоуъюя'
ALPHA = 'абвгдежзийклмнопрстуфхцчшщъьюя'
CH = {c: i + 2 for i, c in enumerate(ALPHA)}
MAX_LEN = 256
_st = {}

def load(vocab_path):
    _st['vocab'] = {w: i for i, w in enumerate(open(vocab_path, encoding='utf-8').read().split('\n'))}

def fold(w):
    return w.lower().replace(chr(1117), 'и').replace(chr(1104), 'е')

def unmark(s):
    return s.replace(chr(768), '').replace(chr(769), '').replace(NONE, '')

def _keep(seg):
    """marks the voice must still get after unmark(): U+0331 (no stress), and the acute of a stressed "и" standing
    alone (an acronym's last letter "АИ-то", or и́ by hand): unmarked, that "и" is the unstressed conjunction / pronoun"""
    out, k = ([], 0)
    for j, ch in enumerate(seg):
        if ch == NONE:
            out.append((k, NONE))
        elif ch == chr(769) and j and seg[j - 1] in 'иИ' and (j < 2 or not seg[j - 2].isalpha()) \
                and (j + 1 >= len(seg) or not seg[j + 1].isalpha()):
            out.append((k, chr(769)))
        elif ch not in MARKS:
            k += 1
    return out

def _punct(c):
    cp = ord(c)
    return 33 <= cp <= 47 or 58 <= cp <= 64 or 91 <= cp <= 96 or (123 <= cp <= 126) or unicodedata.category(c).startswith('P')

def tokenize(text):
    V = _st['vocab']
    norm = [(d, i) for i, c in enumerate(text) for d in unicodedata.normalize('NFD', c).lower()]
    pre, cur = ([], [])
    for d, i in norm:
        if d.isspace():
            if cur:
                pre.append(cur)
            cur = []
        elif _punct(d):
            if cur:
                pre.append(cur)
            pre.append([(d, i)])
            cur = []
        else:
            cur.append((d, i))
    if cur:
        pre.append(cur)
    ids, offs = ([V['[CLS]']], [-1])
    for p in pre:
        s = ''.join((d for d, _ in p))
        if len(s) > 100:
            ids.append(V['[UNK]'])
            offs.append(p[0][1])
            continue
        out, start = ([], 0)
        while start < len(s):
            end, hit = (len(s), None)
            while start < end:
                sub = ('##' if start else '') + s[start:end]
                if sub in V:
                    hit = V[sub]
                    break
                end -= 1
            if hit is None:
                out = [(V['[UNK]'], p[0][1])]
                break
            out.append((hit, p[start][1]))
            start = end
        for t, o in out:
            ids.append(t)
            offs.append(o)
    ids, offs = (ids[:MAX_LEN - 1], offs[:MAX_LEN - 1])
    return (ids + [V['[SEP]']], offs + [-1])

def _words(plain):
    out = []
    for k, m in enumerate(TOK.finditer(plain)):
        w = fold(m.group())
        nv = sum((ch in VOW for ch in w))
        if nv >= 2:
            cap = m.group()[0].isupper()
            first = k == 0 or plain[:m.start()].rstrip()[-1:] in '.!?…—–-"„“«' or (not plain[:m.start()].strip())
            out.append([m.start(), m.end(), w, nv, cap, cap and (not first)])
    return out

def _decomp(tok):
    for pre, base in ((1117, 'и'), (1037, 'И'), (1104, 'е'), (1024, 'Е')):
        tok = tok.replace(chr(pre), base + GRAVE)
    return tok

def _manual(tok):
    n, ms = (0, [])
    for ch in fold(tok):
        if ch in VOW:
            n += 1
        elif ch in MARKS and n and (n - 1 not in ms):
            ms.append(n - 1)
    if len(ms) > 1:
        return (sorted(ms), n)
    if ms:
        return (ms[0], n)
    return (-1 if NONE in tok else None, n)

def _segments(text):
    parts = re.split('((?<=[.!?…])\\s+|\\n)', text)
    return [(parts[i], parts[i + 1] if i + 1 < len(parts) else '') for i in range(0, len(parts), 2)]

def _feats(plain, ws):
    ids, offs = tokenize(plain.lower())
    tw = []
    for o in offs:
        k = -1
        if o >= 0:
            for j, w in enumerate(ws):
                if w[0] <= o < w[1]:
                    k = j
                    break
        tw.append(k)
    L = max([len(w[2]) for w in ws] + [1])
    V = max([w[3] for w in ws] + [2])
    chars, vpos, vmask, cap = ([], [], [], [])
    for st, en, w, nv, c, *_ in ws:
        chars.append([CH.get(ch, 1) for ch in w] + [0] * (L - len(w)))
        p = [i for i, ch in enumerate(w) if ch in VOW]
        vpos.append(p + [0] * (V - len(p)))
        vmask.append([1] * len(p) + [0] * (V - len(p)))
        cap.append(float(c))
    return {'ids': ids, 'tok_word': tw, 'chars': chars, 'vpos': vpos, 'vmask': vmask, 'cap': cap, 'Nw': len(ws), 'L': L, 'V': V}

def _num_mark(tok):
    i = NUM_STRESS.get(fold(tok))
    if i is None or _manual(tok)[0] is not None:
        return tok
    pos = [k for k, ch in enumerate(fold(tok)) if ch in VOW]
    return tok[:pos[i] + 1] + GRAVE + tok[pos[i] + 1:] if i < len(pos) else tok

def prepare(text):
    text = normalize_text(text, stress=True, mark='grave', stress_fn=lambda w: None, keep_none=True)
    text = TOK.sub(lambda m: _decomp(m.group()) if _manual(m.group())[1] >= 2 else m.group(), text)
    text = TOK.sub(lambda m: _num_mark(m.group()), text)
    segs, sents, manual, feats, nones = (_segments(text), [], [], [], [])
    for seg, _ in segs:
        nones.append(_keep(seg))
        plain = unmark(seg)
        ws = [[st, en, w, nv, cap] for st, en, w, nv, cap, name in _words(plain)]
        manual.append([vi for vi, nv in map(_manual, (m.group() for m in TOK.finditer(seg))) if nv >= 2])
        sents.append((plain, ws))
        need = any((mi is None for mi in manual[-1]))
        feats.append(_feats(plain, ws) if need else None)
    _st['state'] = (segs, sents, manual, nones)
    return feats

def finish(preds):
    segs, sents, manual, nones = _st['state']
    out, voice, info = ([], [], [])
    for (seg, sep), (plain, ws), man, ps, nn in zip(segs, sents, manual, preds, nones):
        ins = []
        for k, ((st, en, w, _, _), mi) in enumerate(zip(ws, man)):
            if mi == -1:
                continue
            if mi is not None:
                idxs, conf, src = (mi if isinstance(mi, list) else [mi], 1.0, 'manual')
            elif ps:
                idxs, conf, src = ([int(ps[k][0])], ps[k][1], 'model')
            else:
                continue
            pos = [i for i, ch in enumerate(fold(plain[st:en])) if ch in VOW]
            for idx in idxs:
                ins.append((st + pos[min(idx, len(pos) - 1)] + 1, GRAVE))
                info.append({'word': plain[st:en], 'src': src, 'idx': idx, 'conf': round(float(conf), 3)})

        def put(xs):
            res, last = ([], 0)
            for p, c in xs:
                res += [plain[last:p], c]
                last = p
            return ''.join(res) + plain[last:] + sep
        out.append(put(ins))
        voice.append(put(sorted(ins + nn, key=lambda x: x[0])))
    return (''.join(out), info, ''.join(voice))
