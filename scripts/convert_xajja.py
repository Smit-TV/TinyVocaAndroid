"""The voice of Xajja TTS (Thai; the network of TinyVoca-Vi, a kind of tiny-voca) as an ONNX model. Its weights are published in a file format of
their own, voice.bin, and computed by a program in Rust (code/tinyvoice/engine); this is the same computation. New are the inputs "pitch_shift"
and "pitch_range"; the room, the level and the limiter that the program adds to the voice are left out. The place in the syllable, a third
input there, is part of the token here: 54 more for a consonant that ends a syllable.

The list of words, words.bin, is likewise packed; its two tables come from the author's own reader (words.rs): words.tsv has a word, twice its
count and its syllables, dump.tsv the logarithm of the total, the common words (C) and the English ones (L).

Two later voices are read here too. "Kangwan" (still TV01) has twelve dials for the feeling and one more part for the noise; the input "voice" chooses one
of four settings of the dials. "Anu" (TV02) is a much smaller network that uses each of its layers several times; see Small.

Usage: convert_xajja.py voice.bin OUT_DIR [words.tsv dump.tsv]"""
import gzip
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

source, out = Path(sys.argv[1]), Path(sys.argv[2])
SYMBOLS = ("<pad> <bos> <eos> <sp> , . ? ! ; : — <phr> p pʰ b t tʰ d k kʰ tɕ tɕʰ ʔ f s h m n ŋ r l w j i iː e eː ɛ ɛː ɯ ɯː ɤ ɤː a aː u uː o oː ɔ ɔː ia ɯa ua").split()
HOP, FFT, BINS, RATE = 256, 1024, 513, 24000


class Reader:
    """pack.rs: all numbers through one adaptive binary range coder."""

    def __init__(self, data):
        self.data, self.at, self.range, self.code = data, 0, 0xFFFFFFFF, 0
        self.plain, self.small = ([[32768, 32768, 0] for _ in range(n)] for n in (3 * 256, 80 * 128))
        for _ in range(4):
            self.byte()

    def byte(self):
        self.code = (self.code << 8 | (self.data[self.at] if self.at < len(self.data) else 0)) & 0xFFFFFFFF
        self.at += 1

    def refill(self):
        while self.range < 1 << 24:
            self.range <<= 8
            self.byte()

    def tree(self, chances, start, bits):
        i = 1
        for _ in range(bits):
            m = chances[start + i]
            bound = (self.range >> 12) * min(max((m[0] + m[1]) >> 5, 1), 4095)
            one = self.code < bound
            if one:
                self.range = bound
            else:
                self.code -= bound
                self.range -= bound
            to, n = 65535 * one, (m[2] + 1).bit_length()
            m[0] += (to - m[0]) >> min(n, 5)
            m[1] += (to - m[1]) >> min(n, 8)
            m[2] += m[2] < 254
            i = 2 * i + one
            self.refill()
        return i - (1 << bits)

    def eight(self, table, flat):
        high = self.tree(self.plain, table * 256, 8 - flat)
        self.range >>= flat
        low = min(self.code // self.range, (1 << flat) - 1)
        self.code -= low * self.range
        self.refill()
        return high << flat | low

    def half(self):
        high = self.eight(1, 0)
        return struct.unpack("<e", struct.pack("<H", high << 8 | self.eight(2, 8)))[0]

    def tensor(self, *shape):
        o, i, k = (*shape, 1, 1)[:3]
        kind, count = self.eight(2, 8), o * i * k
        bits, axis = kind & 15, kind >> 4
        if kind == 1:
            values = [struct.unpack(">f", bytes(self.eight(2, 8) for _ in range(4)))[0] for _ in range(count)]
        elif not 2 <= bits <= 8 or axis > 2:
            values = [self.half() for _ in range(count)]
        else:
            d = (o, i, k)
            n, inner = d[axis], math.prod(d[axis + 1:])
            outer, middle = count // n // inner, (1 << (bits - 1)) - 1
            scales = [self.half() for _ in range(n)]
            values, columns = [0.0] * count, [512] * (outer * inner)
            for s, scale in enumerate(scales):
                row = 512
                for c in range(outer * inner):
                    if bits == 8:
                        q = self.eight(0, 4)
                    else:
                        q = self.tree(self.small, (10 * bits + min((row + columns[c]) >> 8, 9)) * 128, bits)
                        a = abs(q - middle) << (12 - bits)
                        row += (a - row) >> 4
                        columns[c] += (a - columns[c]) >> 3
                    values[(c // inner * n + s) * inner + c % inner] = (q - middle) * scale
        return torch.tensor(values, dtype=torch.float32).reshape(shape)


class DFT(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x):
        return torch.view_as_real(torch.fft.rfft(x[..., 0], dim=-1))

    @staticmethod
    def symbolic(g, x):
        return g.op("DFT", x, axis_i=2, onesided_i=1).setType(x.type().with_sizes([1, None, BINS, 2]))


class InverseDFT(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x):
        return torch.view_as_real(torch.fft.ifft(torch.view_as_complex(x.contiguous()), dim=-1))

    @staticmethod
    def symbolic(g, x):
        return g.op("DFT", x, axis_i=2, inverse_i=1).setType(x.type())


class Linear(nn.Module):
    def __init__(self, r, i, o, k=1, groups=1, offsets=True):
        super().__init__()
        self.k, self.groups = k, groups
        w = r.tensor(o, i, k)
        self.w, self.b = nn.Parameter(w if k > 1 else w[..., 0].T.contiguous()), nn.Parameter(r.tensor(o) if offsets else torch.zeros(o))

    def forward(self, x):
        if self.k == 1:
            return x @ self.w + self.b
        return F.conv1d(x.transpose(1, 2), self.w, self.b, padding=self.k // 2, groups=self.groups).transpose(1, 2)


class Norm(nn.Module):
    def __init__(self, r, c):
        super().__init__()
        self.w, self.b = nn.Parameter(r.tensor(c)), nn.Parameter(r.tensor(c))

    def forward(self, x):
        return F.layer_norm(x, self.w.shape, self.w, self.b, EPSILON)


class Hiss(torch.autograd.Function):
    """White noise from -1 to 1, drawn anew at each run"""
    @staticmethod
    def forward(ctx, like):
        return torch.rand_like(like) * 2 - 1

    @staticmethod
    def symbolic(g, like):
        return g.op("RandomUniformLike", like, high_f=1.0, low_f=-1.0).setType(like.type())


# happy, sad, excited, cold, scolding, assistant, loud, whisper, soft, level and range of the pitch, brightness: as js/manner.mjs has them
FEELINGS = {"neutral": None, "sad": 1, "excited": 2, "scolding": 4}


def feelings(dials):
    rows = torch.zeros(len(FEELINGS), dials)
    for row, dial in zip(rows, FEELINGS.values()):
        if dial is not None:
            row[dial] = 1
    return rows


class Block(nn.Module):
    def __init__(self, r, heads, c, ff):
        super().__init__()
        self.heads, self.width = heads, c
        self.n1, self.qkv, self.out, self.n2 = Norm(r, c), Linear(r, c, 3 * c), Linear(r, c, c), Norm(r, c)
        self.dw, self.up, self.down = Linear(r, 1, c, 7, c), Linear(r, c, ff), Linear(r, ff, c)

    def forward(self, x):
        b, n, c = *x.shape[:2], self.width
        w = c // self.heads
        q, k, v = self.qkv(self.n1(x)).reshape(b, n, 3, self.heads, w).permute(2, 0, 3, 1, 4)
        angle = torch.arange(n, dtype=torch.float32)[:, None] * torch.exp(-math.log(10000) * 2 * torch.arange(w // 2) / w)
        cos, sin = torch.cos(angle), torch.sin(angle)

        def turn(y):
            even, odd = y[..., 0::2], y[..., 1::2]
            return torch.stack((even * cos - odd * sin, even * sin + odd * cos), -1).flatten(-2)

        y = torch.softmax(turn(q) @ turn(k).transpose(-1, -2) / math.sqrt(w), -1) @ v
        x = x + self.out(y.transpose(1, 2).reshape(b, n, c))
        return x + self.down(F.gelu(self.up(self.dw(self.n2(x)))))


class Stack(nn.Sequential):
    def __init__(self, r, layers, heads, c, ff):
        super().__init__(*[Block(r, heads, c, ff) for _ in range(layers)], Norm(r, c))


class Layer(nn.Module):
    def __init__(self, r, c, hidden):
        super().__init__()
        self.dw, self.norm, self.up, self.down = Linear(r, 1, c, 7, c), Norm(r, c), Linear(r, c, hidden), Linear(r, hidden, c)

    def forward(self, x):
        return x + self.down(F.gelu(self.up(self.norm(self.dw(x)))))


class Xajja(nn.Module):
    space = None

    def __init__(self, data):
        super().__init__()
        self.dials = data[146] if data[147] else 0  # the first voice has zeros there
        self.less = struct.unpack_from("<f", data, 40 + 27 * 4)[0]
        assert data[:4] == b"TV01" and struct.unpack_from("<I", data, 4)[0] == len(data)
        heads, le, lp, la, lv, n0, n1, n2, c, ff, pred, vd, vh = struct.unpack_from("<13H", data, 12)
        self.quiet, self.lowest, self.highest, self.middle = struct.unpack_from("<4f", data, 40)
        r = Reader(data[160:])
        phonemes, tones, places = (r.tensor(n, c) for n in (n0, n1, n2))
        assert (n0, n1, n2) == (54, 6, 4)
        # the place follows from the sound: 3 for marks, 0 or 2 (the second 54) for consonants, 1 for vowels
        place = torch.tensor([3 if i < 12 else 0 if i < 33 else 1 for i in range(54)])
        self.phonemes = nn.Parameter(torch.cat((phonemes + places[place], phonemes + places[2])))
        self.tones = nn.Parameter(tones)
        if self.dials:
            chosen = feelings(self.dials)
            self.on_symbols, self.on_frames = (nn.Parameter(chosen @ r.tensor(c, self.dials).T) for _ in range(2))
        self.encoder = Stack(r, le, heads, c, ff)
        self.d1, self.dn1, self.d2, self.dn2, self.d3 = Linear(r, c, pred, 3), Norm(r, pred), Linear(r, pred, pred, 3), Norm(r, pred), Linear(r, pred, 2)
        self.place = Linear(r, 3, c)
        self.prosody, self.phead, self.pback = Stack(r, lp, heads, c, ff), Linear(r, c, 3), Linear(r, 3, c)
        self.acoustic = Stack(r, la, heads, c, ff)
        self.input, self.pulse = Linear(r, c, vd, 7), Linear(r, 2 * BINS, vd)
        self.layers = nn.Sequential(*[Layer(r, vd, vh) for _ in range(lv)])
        self.last, self.head = Norm(r, vd), Linear(r, vd, 4 * BINS)
        self.hiss = Linear(r, vd, BINS) if self.dials else None
        self.prepare()

    def prepare(self):
        window = 0.5 - 0.5 * torch.cos(2 * math.pi * torch.arange(FFT, dtype=torch.float64) / FFT)
        self.register_buffer("window", window.float(), persistent=False)
        parts = (window ** 2).reshape(4, HOP)
        self.register_buffer("first", (1 / parts[:3].sum(0)).float(), persistent=False)
        self.register_buffer("others", (1 / parts.sum(0)).float(), persistent=False)
        audible = torch.ones(BINS)
        audible[[0, 1, BINS - 1]] = 0
        self.register_buffer("audible", audible, persistent=False)

    def pulses(self, pitch, voiced):
        """Band-limited pulses at the pitch, one more frame of which is given than wanted."""
        step = torch.arange(HOP, dtype=torch.float64) / HOP
        a, b = pitch[0, :-1, None].double(), pitch[0, 1:, None].double()
        hz = torch.exp(a + (b - a) * step).reshape(-1)
        turns = torch.cumsum(hz / RATE, 0)
        turns = turns - torch.floor(turns)
        turns = torch.where(turns > 0.5, turns - 1, turns)
        turns = torch.where(turns.abs() < 1e-7, torch.full_like(turns, 1e-7), turns)
        harmonics = (0.47 * RATE / hz).clamp_min(1)
        whole = torch.floor(harmonics)

        def of(x, function):
            return function((2 * math.pi * (x - torch.round(x))).float())

        core = of((whole + 0.5) * turns, torch.sin) / (2 * torch.sin((math.pi * turns).float())) - 0.5
        core = core + (harmonics - whole).float() * of((whole + 1) * turns, torch.cos)
        a, b, step = voiced[0, :-1, None], voiced[0, 1:, None], step.float()
        return core * torch.sqrt(2 / harmonics.float()) * (a * (1 - step) + b * step).reshape(-1)

    def lengths(self, tokens, stress, voice):
        x = self.phonemes[tokens] + self.tones[stress]
        if self.dials:
            x = x + self.on_symbols[voice]
        hidden = self.encoder(x)
        return hidden, self.d3(self.dn2(F.gelu(self.d2(self.dn1(F.gelu(self.d1(hidden)))))))

    def frames(self, x, tokens, stress, owner, starts, durations, voice):
        """The hidden numbers of each frame, and where in its sound it is"""
        size = durations[0][owner].float()
        frame = torch.arange(owner.shape[0])
        at = ((frame - starts[0][owner]).float() + 0.5) / size.clamp_min(1)
        x = x[:, owner] + self.place(torch.stack((at, 1 - at, torch.log(size + 1) / 4), -1)[None])
        return x + self.on_frames[voice] if self.dials else x

    def melody(self, x, voice):
        h = self.prosody(x)
        return h, self.phead(h)

    def sound(self, h, voice):
        """acoustic layers, and the way into the vocoder"""
        return self.input(self.acoustic(h))

    def filters(self, x, spectrum, voice):
        x = self.last(self.layers(x + self.pulse(spectrum)))
        return self.head(x), self.hiss(x) if self.dials else None

    def forward(self, tokens, stress, voice, speed, pitch_shift, pitch_range):
        given = tokens
        if self.space is not None:  # a symbol this voice does not know: it gets no time
            keep = torch.nonzero(tokens[0] != self.space)[:, 0]
            tokens, stress = tokens[:, keep], stress[:, keep]
        hidden, d = self.lengths(tokens, stress, voice)
        silent = stress == 0
        wanted = (torch.exp(d[..., 0].clamp(0, 5.525453)) - 1) / speed
        ends = torch.round(torch.cumsum(torch.where(~silent | (d[..., 1] > 0), wanted, torch.zeros_like(wanted)), 1)).long()
        durations = torch.maximum(ends - F.pad(ends[:, :-1], (1, 0)), (~silent).long())
        starts = torch.cumsum(durations, 1) - durations
        n = durations.sum().clamp_min(1)
        frame = torch.arange(n)
        owner = (torch.cumsum(durations, 1)[0][None] <= frame[:, None]).long().sum(1).clamp_max(tokens.shape[1] - 1)
        x = self.frames(hidden, tokens, stress, owner, starts, durations, voice)
        h, p = self.melody(x, voice)
        voiced = (p[..., 1] > 0).to(p.dtype)
        mean = (p[..., 0] * voiced).sum(1, keepdim=True) / voiced.sum(1, keepdim=True).clamp_min(1)
        pitch = mean + (p[..., 0] - mean) * pitch_range
        a = self.sound(h + self.pback(torch.stack((pitch.clamp(-2, 1.5), voiced, p[..., 2].clamp(-4.5, 3)), -1)), voice)
        pitch = (pitch + pitch_shift + self.middle).clamp(self.lowest, self.highest)
        loud = torch.sigmoid(p[..., 1])
        wave = self.pulses(torch.cat((pitch, pitch[:, -1:]), 1), torch.cat((loud, loud[:, -1:]), 1))
        wave = F.pad(wave[None], (FFT // 2, FFT // 2)).reshape(1, -1, HOP)
        rows = torch.cat([wave[:, k:n + k] for k in range(4)], -1) * self.window
        real, imaginary = DFT.apply(rows[..., None]).unbind(-1)
        head, hiss = self.filters(a, torch.cat((real, imaginary), -1) * 0.05, voice)
        size, angle, noise, noise_angle = head.split(BINS, -1)
        size, noise = torch.exp(size.clamp(-12, 4)), torch.exp(noise.clamp(-12, 4) - self.quiet * loud[..., None])
        c, s = size * torch.cos(angle), size * torch.sin(angle)
        re = real * c - imaginary * s + noise * torch.cos(noise_angle)
        im = real * s + imaginary * c + noise * torch.sin(noise_angle)
        if hiss is not None:
            white = Hiss.apply(torch.zeros(1, 1).expand(n, HOP)) * (3 ** 0.5 / 384 ** 0.5)
            white = F.pad(white.reshape(1, -1), (FFT // 2, FFT // 2)).reshape(1, -1, HOP)
            a, b = DFT.apply((torch.cat([white[:, k:n + k] for k in range(4)], -1) * self.window)[..., None]).unbind(-1)
            level = torch.exp(hiss.clamp(-12, 4) - self.less * loud[..., None])
            re, im = re + a * level, im + b * level
        re, im = re * self.audible, im * self.audible
        both = torch.stack((torch.cat((re, re[..., 1:-1].flip(-1)), -1), torch.cat((im, -im[..., 1:-1].flip(-1)), -1)), -1)
        y = InverseDFT.apply(both)[..., 0] * self.window
        none = torch.zeros_like(y[:, :1])
        y = torch.cat((none, y, y[:, -1:], none), 1)  # the last frame counts twice, as in training
        parts = [y[:, 3 - k:n + 3 - k, k * HOP:(k + 1) * HOP] for k in range(4)]
        wave = parts[0] + parts[1] + parts[2] + parts[3]
        return torch.cat((wave[:, :1] * self.first, wave[:, 1:] * self.others), 1).reshape(1, -1), (
            durations if self.space is None else torch.zeros_like(given[0]).scatter(0, keep, durations[0])[None])



class Turned(nn.Module):
    """One layer used `times` times, each time after a norm with a scale and a shift of its own, which the dials move"""

    def __init__(self, r, times, c, dials):
        super().__init__()
        self.c = c
        table, by = r.tensor(times, 2 * c), r.tensor(2 * c, dials)
        self.table = nn.Parameter(table[None] + (feelings(dials) @ by.T)[:, None])  # feeling, turn, scale and shift

    def forward(self, x, turn, voice):
        scale, shift = self.table[voice, turn].chunk(2, -1)
        return F.layer_norm(x, (self.c,), None, None, EPSILON) * (1 + scale) + shift


class Joined(nn.Module):
    """3 frames of each channel to one, then a linear layer"""

    def __init__(self, r, c):
        super().__init__()
        self.dw, self.up = Linear(r, 1, c, 3, c), Linear(r, c, c)

    def forward(self, x):
        return self.up(self.dw(x))


class At(nn.Module):
    """A Turned at one of its turns, in the place of a norm"""

    def __init__(self, norm):
        super().__init__()
        self.norm, self.turn, self.voice = [norm], 0, None  # in a list: its weights are the layer's

    def forward(self, x):
        return self.norm[0](x, self.turn, self.voice)


class Again(nn.Module):
    """A layer with attention, `times` times"""

    def __init__(self, r, times, heads, c, ff, dials):
        super().__init__()
        self.times, self.norm = times, Turned(r, times, c, dials)
        self.block = Block.__new__(Block)
        nn.Module.__init__(self.block)
        b = self.block
        b.heads, b.width, b.n1 = heads, c, At(self.norm)
        b.n2 = b.n1
        b.dw, b.up, b.down, b.qkv, b.out = Linear(r, 1, c, 7, c), Linear(r, c, ff), Linear(r, ff, c), Linear(r, c, 3 * c), Linear(r, c, c)

    def forward(self, x, voice):
        for k in range(self.times):
            self.block.n1.turn, self.block.n1.voice = k, voice
            x = self.block(x)
        return F.layer_norm(x, (self.norm.c,), None, None, EPSILON)


class AgainLayer(nn.Module):
    """A layer of convolutions, `times` times, with the frames it sees 1, 2, 4 or 8 apart"""

    def __init__(self, r, times, far, c, ff, dials):
        super().__init__()
        self.far = [1 << (far >> 2 * k & 3) for k in range(times)]
        self.norm = Turned(r, times, c, dials)
        self.dw, self.up, self.down = Linear(r, 1, c, 7, c), Linear(r, c, ff), Linear(r, ff, c)

    def forward(self, x, voice):
        for k, far in enumerate(self.far):
            y = F.conv1d(x.transpose(1, 2), self.dw.w, self.dw.b, padding=3 * far, dilation=far, groups=self.dw.groups).transpose(1, 2)
            x = x + self.down(F.gelu(self.up(self.norm(y, k, voice))))
        return x


class Small(Xajja):
    """TV02: Anu"""

    def __init__(self, data):
        nn.Module.__init__(self)
        assert data[:4] == b"TV02" and struct.unpack_from("<I", data, 4)[0] == len(data)
        heads, le, lp, la, lv, n0, n1, n2, c, ff = struct.unpack_from("<10H", data, 12)
        self.quiet, self.lowest, self.highest, self.middle = struct.unpack_from("<4f", data, 40)
        self.less, self.dials = struct.unpack_from("<f", data, 40 + 27 * 4)[0], data[146]
        e, rh, rk, bands, self.space, far, far_out = data[152:159]
        r, dials, chosen = Reader(data[160:]), self.dials, feelings(data[146])
        self.width = c
        phonemes, tones, places = (r.tensor(n, e) for n in (n0, n1, n2))
        join = Linear(r, e, c)
        assert (n0, n1, n2) == (54, 6, 4)
        place = torch.tensor([3 if i < 12 else 0 if i < 33 else 1 for i in range(54)])
        self.phonemes = nn.Parameter(torch.cat((phonemes + places[place], phonemes + places[2])) @ join.w + join.b)
        self.tones = nn.Parameter(tones @ join.w)
        self.on_symbols, self.on_frames = (nn.Parameter(chosen @ r.tensor(c, dials).T) for _ in range(2))
        self.encoder = Again(r, le, heads, c, ff, dials)
        self.d1, self.d2, self.d3 = Joined(r, c), Joined(r, c), Linear(r, c, 2)
        self.by_length = nn.Parameter(chosen @ r.tensor(2, dials).T)
        self.place = Linear(r, 6, c, offsets=False)
        self.prosody, self.phead = Again(r, lp, heads, c, ff, dials), Linear(r, c, 3)
        self.by_pitch = nn.Parameter(chosen @ r.tensor(3, dials).T)
        self.pback, self.acoustic = Linear(r, 3, c), AgainLayer(r, la, far, c, ff, dials)
        self.narrow, self.pulse = Linear(r, 2 * BINS, rh, offsets=False), Linear(r, rh, c)
        self.layers = AgainLayer(r, lv, far_out, c, ff, dials)
        self.tight, self.head, self.hiss = Linear(r, c, rk, offsets=False), Linear(r, rk, 4 * BINS), Linear(r, c, bands)
        # the bands of the noise are evenly spaced in mel
        at = torch.log(1 + torch.arange(BINS, dtype=torch.float64) * RATE / FFT / 700) / math.log(1 + RATE / 2 / 700) * (bands - 1)
        low = at.long().clamp_max(bands - 2)
        spread = torch.zeros(bands, BINS, dtype=torch.float64)
        spread[low, torch.arange(BINS)] = 1 - (at - low)
        spread[low + 1, torch.arange(BINS)] += at - low
        self.register_buffer("spread", spread.float(), persistent=False)
        self.prepare()

    def plain(self, x):
        return F.layer_norm(x, (self.width,), None, None, EPSILON)

    def lengths(self, tokens, stress, voice):
        hidden = self.encoder(self.phonemes[tokens] + self.tones[stress] + self.on_symbols[voice], voice)
        return hidden, self.d3(self.plain(F.gelu(self.d2(self.plain(F.gelu(self.d1(hidden))))))) + self.by_length[voice]

    def frames(self, x, tokens, stress, owner, starts, durations, voice):
        frame, size = torch.arange(owner.shape[0]).float(), durations[0][owner].float()
        r = (frame - starts[0][owner].float() + 0.5) / size.clamp_min(1)
        # a unit is a syllable or a pause; it begins with a consonant that does not end a syllable, or where sound and silence change
        silent, first = stress[0] == 0, (tokens[0] >= 12) & (tokens[0] < 33) & (stress[0] > 0)
        new = first | (silent != torch.cat((~silent[:1], silent[:-1])))
        unit = torch.cumsum(new.long(), 0) - 1
        same = (unit[:, None] == unit[None]).long()
        whole = (same * durations[0]).sum(1)
        before = ((unit[:, None] > unit[None]).long() * durations[0]).sum(1)
        s = (frame - before[owner].float() + 0.5) / whole[owner].float().clamp_min(1)
        all_ = (frame + 0.5) / owner.shape[0]
        at = torch.stack((r, 1 - r, torch.log(size.clamp_min(1)) / 3, s, s * s, all_), -1)
        return x[:, owner] + self.place(at[None]) + self.on_frames[voice]

    def melody(self, x, voice):
        h = self.prosody(x, voice)
        return h, self.phead(h) + self.by_pitch[voice]

    def sound(self, h, voice):
        return self.plain(self.acoustic(h, voice))

    def filters(self, x, spectrum, voice):
        x = self.plain(self.layers(x + self.pulse(self.narrow(spectrum)), voice))
        return self.head(self.tight(x)), self.hiss(x) @ self.spread


EPSILON = 1e-5
if __name__ == "__main__":
    data = source.read_bytes()
    model = (Small if data[:4] == b"TV02" else Xajja)(data).eval()
    print(sum(p.numel() for p in model.parameters()), "weights")
    out.mkdir(parents=True, exist_ok=True)
    names = ["tokens", "stress", "voice", "speed", "pitch_shift", "pitch_range"]
    example = (torch.tensor([[1, 24, 43, 85, 3, 13, 50, 2]]), torch.tensor([[0, 2, 2, 2, 0, 3, 3, 0]]), torch.zeros(1, dtype=torch.long), torch.ones(1), torch.zeros(1), torch.ones(1))
    with torch.no_grad():
        torch.onnx.export(model, example, str(out / "model.onnx"), input_names=names, output_names=["audio", "durations"], opset_version=17, dynamo=False,
                          dynamic_axes={"tokens": {1: "n"}, "stress": {1: "n"}, "audio": {1: "samples"}, "durations": {1: "n"}})
    both = SYMBOLS + [s + "." for s in SYMBOLS]  # "p." ends a syllable
    json.dump({"sample_rate": RATE, "hop": HOP, "symbols": both, "frontend_fingerprint": "xajja-0.1", "inputs": names if model.dials else names[:2] + names[3:],
               **({"voices": list(FEELINGS)} if model.dials else {}), **({"spoken": True} if model.dials else {}), "outputs": ["audio", "durations"]},
              open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False)
    print((out / "model.onnx").stat().st_size)

if len(sys.argv) > 3:
    total, *rows = Path(sys.argv[4]).read_text(encoding="utf-8").split("\n")
    rows = [row.split("\t") for row in rows if row]
    lines = [total, " ".join("*" * int(row[2]) + row[1] for row in rows if row[0] == "C"), " ".join(f"{row[1]}={row[2]}" for row in rows if row[0] == "L")]
    text = "\n".join(lines) + "\n" + Path(sys.argv[3]).read_text(encoding="utf-8")
    (out / "words.txt.gz").write_bytes(gzip.compress(text.encode("utf-8"), 9, mtime=0))
