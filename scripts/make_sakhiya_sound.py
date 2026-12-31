"""The two small ONNX parts that join the published models of the Sakhiya voices (github.com/NikitHamal/Sakhiya, code MIT). The licence of the models lets
an app ship them only unchanged, so nothing here reads or changes their weights: it is only arithmetic, written after docs/tts.js and docs/laya_sf.js.
    model.onnx (the author's laya_enc) -> lengths.onnx -> decoder.onnx (laya_dec) -> vocoder.onnx
Each takes what it needs, by name, from the input and from all before it. The author's small change of the pitch before a comma is left out.
"marks", one for each token: 1 for a sound that is made and then cut away (a voice swallows a word that stands alone), 2 for one of a letter, which is
held until it is long enough to be heard (frontends/ne/adapter.py adds them to the stress marks, as 4 and 8).
Usage: make_sakhiya_sound.py CONFIG.json OUT_DIR [voiced]   (voiced: the decoder has an output voiced_f)"""
import json
import math
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

HOP, SR, STEPS = 256, 24000, 1 << 24


def kernels(fft):
    window = 0.5 - 0.5 * torch.cos(2 * math.pi * torch.arange(fft, dtype=torch.float64) / fft)
    spectrum = torch.fft.rfft(torch.diag(window), dim=-1)
    unit = torch.eye(fft // 2 + 1, dtype=torch.complex128)
    back = torch.cat((torch.fft.irfft(unit, n=fft, dim=-1), torch.fft.irfft(unit * 1j, n=fft, dim=-1))) * window
    return torch.cat((spectrum.real.T, spectrum.imag.T))[:, None].float().contiguous(), back[:, None].float().contiguous(), (window ** 2).float()[None, None].contiguous()


def lifter(size, first):
    s = 1 / (1 + (first + torch.arange(size, dtype=torch.float32)) / 4)
    if not first:
        s[0] = 2
    return s


class Lengths(nn.Module):
    def __init__(self, c):
        super().__init__()
        n = len(c["symbols"])
        def mask(ids): return torch.zeros(n, dtype=torch.bool).index_fill(0, torch.tensor(list(ids)), True)
        kinds = c.get("sound_kind") or c.get("sound_kinds")
        self.split = bool(kinds) and c.get("split_band") is not False
        at = {s: i for i, s in enumerate(c["symbols"])}
        for name, value in dict(phone=mask(c["phone_ids"]), edge=mask(c["edge_ids"]), vowel=mask(c["vowel_ids"]), kind=torch.tensor(kinds or [0] * n),
                                hiss=mask([at[s] for s in ("s", "ʃ", "ts", "tsʰ", "tʃ") if s in at])).items():
            self.register_buffer(name, value, persistent=False)
        self.comma, self.least = c["comma_id"], max(14, c["comma_min_frames"])
        self.chh, self.short = at.get("tsʰ", -1), at.get("ʌ", -1) if "tsʰ" in at else -1
        self.open, self.consonant = float(c.get("open_limit", 7800)), float(c.get("consonant_limit", 2600))

    def forward(self, tokens, marks, speed, hidden, dur_log, pause_logit):
        phone = self.phone[tokens]
        frames = torch.round((torch.exp(dur_log.clamp(0, math.log1p(400))) - 1) / speed).clamp_min(1)
        frames = torch.where(phone | self.edge[tokens] | (pause_logit > 0), frames, torch.zeros_like(frames))
        place = torch.arange(tokens.shape[1], device=tokens.device)[None]
        comma = (tokens == self.comma) & (place > 0) & (place < tokens.shape[1] - 2)
        frames = torch.where(comma, frames.clamp_min(self.least), frames)
        no = torch.zeros_like(tokens[:, :1], dtype=torch.bool)
        next_phone = torch.cat((phone[:, 1:], no), 1)
        last_short = (tokens == self.short) & ~next_phone  # छ at the end of a word was recorded longer than other endings
        chh = tokens == self.chh
        pair = (chh & torch.cat((last_short[:, 1:], no), 1)) | (last_short & torch.cat((no, chh[:, :-1]), 1))
        hidden_mark = marks == 1
        some = hidden_mark.any()
        frames = torch.where(pair & ~some, torch.round(frames * 0.86).clamp_min(1), frames)
        # a letter: its vowels are held
        letter, wanted = marks == 2, torch.round(40 / speed.clamp_min(0.7)).clamp_min(14)
        held = letter & self.vowel[tokens]
        everything, vowels = (torch.where(m, frames, torch.zeros_like(frames)).sum(1) for m in (letter, held))
        by = ((vowels + (wanted - everything).clamp_min(0)) / vowels.clamp_min(1)).clamp_max(3)
        frames = torch.where(held, torch.round(frames * by), frames)
        durations = frames.long()
        ends = durations.cumsum(1)
        frame = torch.arange(ends[0, -1], device=tokens.device)[None]
        index = (ends[:, None, :] <= frame[:, :, None]).long().sum(-1)
        owned = durations.gather(1, index)
        offset = frame - (ends.gather(1, index) - owned)
        relative = (offset.to(hidden.dtype) + 0.5) / owned
        feat = torch.stack((relative, 1 - relative, torch.log1p(owned.to(hidden.dtype)) / 4), -1)
        expanded = hidden.gather(1, index[..., None].expand(-1, -1, hidden.shape[-1]))
        said = tokens.gather(1, index)
        vowel = self.vowel[said].to(hidden.dtype)
        kind = self.kind[said]
        limit = torch.where(kind == 1, self.open, torch.where((kind == 2) | (kind == 4), self.consonant, 0.0)).to(hidden.dtype)
        # a vowel at the end of a word turns breathy: its buzz closes over the last eight frames
        left = (owned - offset).to(hidden.dtype)
        top = min(self.open, 7800.0)
        closing = self.vowel[said] & ~next_phone.gather(1, index) & (left <= 8)
        limit = torch.where(closing, torch.minimum(limit, top + (2000.0 - top) * (1 - (left - 1) / 8)), limit)
        edges = torch.cat((durations[:, :1] * self.edge[tokens[:, :1]], durations[:, -1:] * self.edge[tokens[:, -1:]]), 1)
        # what is to be heard, in frames: from the last one before it to the third after it
        heard = ~hidden_mark & ~self.edge[tokens]
        first = heard & (heard.long().cumsum(1) == 1)
        last = heard & (heard.long().flip(1).cumsum(1).flip(1) == 1)
        begin = torch.where(first, ends - durations, torch.zeros_like(ends)).sum(1)
        end = torch.where(last, ends, torch.zeros_like(ends)).sum(1)
        cut = torch.cat((torch.where(hidden_mark[:, 1], (begin - 1).clamp_min(0), torch.zeros_like(begin)),
                         torch.where(hidden_mark[:, -2], torch.minimum(end + 3, ends[:, -1]), ends[:, -1])))
        return expanded, feat, vowel, limit, self.hiss[said].to(hidden.dtype), edges, cut, durations


class Sound(nn.Module):
    """`given`: the random numbers come from outside, to compare with laya_sf.js."""
    def __init__(self, c, split, given=False):
        super().__init__()
        self.c, self.split, self.given = c, split, given
        for name, fft in (("h", 512), ("n", 256)):
            for part, value in zip(("ahead", "back", "square"), kernels(fft)):
                self.register_buffer(f"{name}_{part}", value, persistent=False)
        causal, anti, noise = c["cep_causal"], c["cep_anti"], c["noise_cep"]
        lift = lifter(causal, 0)
        lift[c["sharpen_from"]:min(causal, c["sharpen_to"])] *= c["sharpen"]
        self.register_buffer("lift", torch.cat((lift, lifter(anti, 1))), persistent=False)
        t = ((torch.arange(noise) - 16) / max(noise - 16, 1)).clamp(0, 1)
        taper = 0.25 + 0.375 * (1 + torch.cos(math.pi * t))
        taper[0] = 1
        self.register_buffer("noise_lift", lifter(noise, 0) * taper, persistent=False)
        for name, fft, places in (("h_turn", 512, [*range(causal), *(-1 - a for a in range(anti))]), ("n_turn", 256, list(range(noise)))):
            angle = 2 * math.pi / fft * torch.tensor(places, dtype=torch.float64)[:, None] * torch.arange(fft // 2 + 1)[None]
            self.register_buffer(name, torch.cat((torch.cos(angle), -torch.sin(angle)), 1).float(), persistent=False)
        hz = torch.arange(257) * (SR / 512)
        self.register_buffer("hz", hz, persistent=False)
        self.register_buffer("rumble", torch.sigmoid((hz - 90) / 12), persistent=False)
        self.register_buffer("rise", ((hz - c["phase_noise_start"]) / (c["phase_noise_full"] - c["phase_noise_start"])).clamp(0, 1) * c["phase_noise"], persistent=False)
        width = 2 * c["phase_noise_smooth"] + 1
        k = 0.5 - 0.5 * torch.cos(2 * math.pi * torch.arange(1, width + 1) / (width + 1))
        self.register_buffer("smooth", (k / k.norm())[None, None, :, None], persistent=False)
        self.register_buffer("places", torch.arange(causal, dtype=torch.float32), persistent=False)
        self.register_buffer("in_frame", torch.arange(HOP, dtype=torch.float32) / HOP, persistent=False)

    def ahead(self, x, name, fft, hop, more=0):
        y = F.conv1d(F.pad(x[:, None], (fft // 2, fft // 2 + more * hop)), getattr(self, name + "_ahead"), stride=hop)
        return y.split(fft // 2 + 1, dim=1)

    def back(self, real, imaginary, name, fft, hop, samples):
        y = F.conv_transpose1d(torch.cat((real, imaginary), 1), getattr(self, name + "_back"), stride=hop)
        weight = F.conv_transpose1d(torch.ones_like(real[:, :1]), getattr(self, name + "_square"), stride=hop)
        return (y / weight.clamp_min(1e-8))[:, 0, fft // 2:fft // 2 + samples]

    def pulses(self, f0, white):
        c = self.c
        low, high = c["f0_min"], c["f0_max"]
        f0 = f0.clamp(low, high)
        ahead = torch.cat((f0[:, 1:], f0[:, -1:]), 1)
        here = (f0 * (1 + c.get("jitter", 0) * white[..., 0])).clamp(low, high)
        loud = (1 + c.get("shimmer", 0) * white[..., 1]).clamp_min(0.2)
        frequency = torch.exp(torch.log(here)[..., None] + torch.log(ahead / here)[..., None] * self.in_frame)
        within = torch.cumsum(frequency / SR, 2)
        whole = within[:, :, -1]
        steps = torch.round((whole - torch.floor(whole)) * STEPS).long()
        start = torch.remainder(torch.cumsum(steps, 1) - steps, STEPS).to(within.dtype) / STEPS
        cycles = within + start[..., None]
        theta = 2 * math.pi * (cycles - torch.floor(cycles)).reshape(1, -1)
        harmonics = (c["harmonic_limit"] * SR / frequency.reshape(1, -1)).clamp_min(1)
        whole = torch.floor(harmonics)
        under = 2 * torch.sin(theta / 2)
        tiny = under.abs() < 1e-5
        core = torch.where(tiny, whole, torch.sin((whole + 0.5) * theta) / torch.where(tiny, torch.ones_like(under), under) - 0.5)
        wave = (core + (harmonics - whole) * torch.cos((whole + 1) * theta)) * torch.sqrt(2 / harmonics)
        return (wave.reshape(1, -1, HOP) * loud[..., None]).reshape(1, -1), theta

    def shaped(self, source, cepstrum, turn, name, fft, hop, white=None):
        """The source through one filter for each step."""
        bins = fft // 2 + 1
        size, angle = (cepstrum @ turn).split(bins, -1)
        if white is not None:
            angle = angle + F.conv2d(white[:, None], self.smooth)[:, 0] * self.rise
        size = torch.exp(size.clamp(-14, 6))
        real, imaginary = (size * torch.cos(angle)).transpose(1, 2), (size * torch.sin(angle)).transpose(1, 2)
        x, y = self.ahead(source, name, fft, hop, 2)
        return self.back(x * real - y * imaginary, x * imaginary + y * real, name, fft, hop, source.shape[1])

    def steps(self, x, steps):
        """Rows for the sub-frames, between those of the frames. -> (rows, function for one number a frame)"""
        frames, count = x.shape[1], steps * x.shape[1] + 1
        at = torch.arange(count + 2, device=x.device).clamp_max(count - 1)
        place = ((at.to(x.dtype) + 0.5) * (torch.as_tensor(frames).to(x.dtype) / count) - 0.5).clamp_min(0)
        place = torch.minimum(place, torch.as_tensor(frames - 1).to(x.dtype))
        a = torch.floor(place).long()
        b = (a + 1).clamp_max(frames - 1)
        part = place - a
        return x.index_select(1, a) * (1 - part)[None, :, None] + x.index_select(1, b) * part[None, :, None]

    def gains(self, raw, taps):
        flat = raw.flatten(1)
        n = len(taps) // 2
        smooth = F.conv1d(F.pad(flat[:, None], (n, n), mode="replicate"), torch.tensor(taps)[None, None])[:, 0]
        return torch.cat((smooth, smooth[:, -1:], smooth[:, -1:], smooth[:, -1:]), 1)

    def forward(self, h_coeffs, n_coeffs, f0_hz, pitch_shift, vowel_mask, limit_hz, hiss, edges, cut, voiced_f=None, white=None):
        c, frames = self.c, f0_hz.shape[1]
        samples = frames * HOP
        f0 = f0_hz * torch.exp(pitch_shift)
        if white is None:
            blank = torch.zeros_like(f0)
            shake, hush, buzz = (torch.randn_like(blank[..., None].expand(-1, -1, n)) for n in (2, HOP, HOP))
            rough = torch.randn_like(torch.zeros(1, 1, 257).expand(1, 2 * frames + 7, 257))
        else:
            shake, hush, buzz, rough = white
        source, theta = self.pulses(f0, shake)
        buzz = buzz.reshape(1, -1) * math.sqrt(0.5 / c["harmonic_limit"])
        if self.split:
            limit = limit_hz if voiced_f is None else limit_hz * (voiced_f > 0.5).to(limit_hz.dtype)
            count = 2 * frames + 1
            limit = limit.index_select(1, torch.div(torch.arange(count, device=f0.device) * frames, count, rounding_mode="floor"))[:, None]
            width = torch.where(limit > 2000, 1600.0, 400.0)
            u = ((self.hz[None, :, None] - (limit - width / 2)) / width).clamp(0, 1)
            keep = torch.where(limit <= 10, torch.zeros_like(u), 0.5 + 0.5 * torch.cos(math.pi * u))
            other = torch.sqrt((1 - keep * keep).clamp_min(0)) * self.rumble[None, :, None]
            (a, b), (d, e) = self.ahead(source, "h", 512, 128), self.ahead(buzz, "h", 512, 128)
            source = self.back(a * keep + d * other, b * keep + e * other, "h", 512, 128, samples)
        else:  # no voice inside s, sh and ch
            inside = hiss * torch.cat((hiss[:, 1:], hiss[:, -1:] * 0), 1) * torch.cat((hiss[:, :1] * 0, hiss[:, :-1]), 1)
            inside = inside[..., None].expand(-1, -1, HOP).reshape(1, -1)
            source = source * (1 - inside) + buzz * inside
        breath = c.get("breath_depth", 0)
        hush = hush.reshape(1, -1)
        if breath:
            gate = torch.exp(c["breath_kappa"] * (-torch.sin(theta) - 1))
            hush = hush * (1 - breath + breath * gate / torch.sqrt((gate * gate).mean()).clamp_min(1e-6))
        split = c["cep_causal"] + c["cep_anti"]
        cepstrum = self.steps(h_coeffs[..., :split], 2) * self.lift
        f = self.steps(f0[..., None], 2).clamp_min(c["f0_min"])
        period = SR / f
        start = c["adaptive_lifter"] * period
        fall = 0.5 + 0.5 * torch.cos(math.pi * ((self.places - start) / ((1 - c["adaptive_lifter"]) * period).clamp_min(1)).clamp(0, 1))
        cepstrum = torch.cat((cepstrum[..., :c["cep_causal"]] * fall, cepstrum[..., c["cep_causal"]:]), -1)
        cepstrum = torch.cat((cepstrum[..., :1] + self.gains(h_coeffs[..., split:], [.25, .5, .25])[..., None], cepstrum[..., 1:]), -1)
        voice = self.shaped(source, cepstrum, self.h_turn, "h", 512, 128, rough)
        n = c["noise_cep"]
        cepstrum = self.steps(n_coeffs[..., :n], 4) * self.noise_lift
        cepstrum = torch.cat((cepstrum[..., :1] + self.gains(n_coeffs[..., n:], [.125, .25, .25, .25, .125])[..., None], cepstrum[..., 1:]), -1)
        noise = self.shaped(hush, cepstrum, self.n_turn, "n", 256, 64) * c["noise_scale"]
        # in vowels the noise stays so much below the voice
        power = [(x.reshape(1, -1, HOP) ** 2).sum(-1) for x in (voice, noise)]
        cap = torch.sqrt((power[0] * 10 ** (c["noise_cap_db"] / 10) / power[1].clamp_min(1e-20 * HOP)).clamp_max(1))
        cap = torch.where(vowel_mask > 0.5, cap, torch.ones_like(cap))
        place = ((torch.arange(samples, device=f0.device).to(f0.dtype) + 0.5) / HOP - 0.5).clamp_min(0)
        place = torch.minimum(place, torch.as_tensor(frames - 1).to(f0.dtype))
        a = torch.floor(place).long()
        part = place - a
        wave = voice + noise * (cap.index_select(1, a) * (1 - part) + cap.index_select(1, (a + 1).clamp_max(frames - 1)) * part)
        at = torch.arange(samples, device=f0.device).to(f0.dtype)[None]
        lead, trail = (edges.to(f0.dtype) * (HOP / 4)).split(1, 1)
        up = ((at - lead) / lead.clamp_min(1)).clamp(0, 1)
        down = ((samples - trail - at) / trail.clamp_min(1)).clamp(0, 1)
        wave = wave * (0.5 - 0.5 * torch.cos(math.pi * up)) * (0.5 - 0.5 * torch.cos(math.pi * down))
        wave = wave * (0.9 / wave.abs().max().clamp_min(1e-6)).clamp_max(1)
        return wave[:, cut[0] * HOP:cut[1] * HOP]


def main():
    c, out = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])
    lengths = Lengths(c).eval()
    n, frames = 9, 40
    voiced = "voiced" in sys.argv[3:]
    tokens = torch.tensor([[c["edge_ids"][0], *c["phone_ids"][:n - 2], c["edge_ids"][1]]])
    options = dict(opset_version=17, do_constant_folding=True, dynamo=False)
    with torch.no_grad():
        torch.onnx.export(lengths, (tokens, torch.tensor([[0] + [1] * 3 + [2] * 2 + [1] * (n - 7) + [0]]), torch.ones(1), torch.randn(1, n, 192), torch.full((1, n), 1.5), torch.zeros(1, n)), str(out / "lengths.onnx"),
                          input_names=["tokens", "marks", "speed", "hidden", "dur_log", "pause_logit"],
                          output_names=["expanded_hidden", "frame_feat", "vowel_mask", "limit_hz", "hiss", "edges", "cut", "durations"],
                          dynamic_axes={**{k: {1: "tokens"} for k in ("tokens", "marks", "hidden", "dur_log", "pause_logit", "durations")},
                                        **{k: {1: "frames"} for k in ("expanded_hidden", "frame_feat", "vowel_mask", "limit_hz", "hiss")}}, **options)
        names = ["h_coeffs", "n_coeffs", "f0_hz", "pitch_shift", "vowel_mask", "limit_hz", "hiss", "edges", "cut"]
        inputs = [torch.randn(1, frames, 98) * .1, torch.randn(1, frames, 36) * .1, torch.full((1, frames), 210.), torch.zeros(1), torch.ones(1, frames),
                  torch.full((1, frames), 9000.), torch.zeros(1, frames), torch.tensor([[3, 3]]), torch.tensor([4, 30])]
        if voiced:
            names.append("voiced_f")
            inputs.append(torch.ones(1, frames))
        torch.onnx.export(Sound(c, lengths.split).eval(), tuple(inputs), str(out / "vocoder.onnx"), input_names=names, output_names=["audio"],
                          dynamic_axes={**{k: {1: "frames"} for k in names if k not in ("pitch_shift", "edges", "cut")}, "audio": {1: "samples"}}, **options)


if __name__ == "__main__":
    main()
