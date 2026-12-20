from dataclasses import asdict, dataclass
import hashlib
import json

from .text import BILINGUAL_SYMBOLS, SYMBOLS

VOICES = ("F1", "M1")
DEFAULT_VOICE = "M1"
# Both voices sound cleaner three semitones lower (less metallic buzz; user, 01.12): log F0, ln 2 / 12 per semitone.
DEFAULT_PITCH_SHIFT = -3 * 0.05776
# A little faster than trained sounds natural (users, 04.12); 1.0 = as predicted. Evaluation keeps 1.0.
DEFAULT_SPEED = 1.2

CHECKPOINT_FORMAT = 4  # 2-3: byte tokens + learned aligner (rejected explicitly).
ANNOTATION_VERSION = 3


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Config:
    # Acoustic features (unchanged since feature schema 2; existing files are reused).
    sample_rate: int = 24000
    hop: int = 256
    n_fft: int = 1024
    n_mels: int = 80
    f0_min: float = 50.0
    f0_max: float = 600.0
    speakers: tuple[str, ...] = VOICES
    # The bilingual inventory extends these original IDs.
    vocab_size: int = len(SYMBOLS)
    # Text encoder and frame-level transformer.
    channels: int = 192
    heads: int = 4
    feedforward: int = 640
    kernel: int = 7
    encoder_layers: int = 4
    prosody_layers: int = 2
    acoustic_layers: int = 5
    dropout: float = 0.1
    predictor_channels: int = 128
    # Source-filter waveform head: harmonic branch and noise branch STFT sizes,
    # causal/anticausal complex-cepstrum orders.
    synth_fft: int = 512
    synth_hop: int = 128
    noise_fft: int = 256
    noise_hop: int = 64
    cep_causal: int = 80
    cep_anti: int = 16
    noise_cep: int = 32
    harmonic_limit: float = 0.47
    # Learned residual spectrum added to the source-filter output (0 = off):
    # complex STFT frames of this size at the acoustic hop, from the decoder
    # states after ``residual_layers`` extra transformer blocks.
    residual_fft: int = 0
    residual_layers: int = 0
    # 1 = two-stage model: the acoustic stack predicts the log-mel (plus pitch and
    # voicing) and a separate neural vocoder (tiny_vanya.vocoder) makes the audio;
    # no source-filter head. ``postnet_layers`` residual conv layers refine the mel.
    mel_output: int = 0
    postnet_layers: int = 0
    # 1 = the mel decoder also sees a harmonic comb drawn from its pitch condition (lines at k*F0 through the mel
    # filterbank), so harmonics land where the pitch says instead of being guessed (mel_output models only).
    harmonic_comb: int = 0
    max_tokens: int = 512
    max_frames: int = 3000
    mel_mean: float = -5.0
    mel_scale: float = 5.0
    energy_mean: float = -4.0
    energy_scale: float = 2.0
    pitch_reference_hz: float = 200.0

    def __post_init__(self):
        if self.vocab_size not in (len(SYMBOLS), len(BILINGUAL_SYMBOLS)):
            raise ValueError(f"vocab_size must match a phoneme inventory: {len(SYMBOLS)} or {len(BILINGUAL_SYMBOLS)}")
        if self.channels % self.heads or (self.channels // self.heads) % 2:
            raise ValueError("channels must be divisible by heads with an even head width")
        if not self.speakers or len(set(self.speakers)) != len(self.speakers):
            raise ValueError("speaker names must be unique and nonempty")
        for fft, hop in ((self.synth_fft, self.synth_hop), (self.noise_fft, self.noise_hop)):
            if fft != 4 * hop or self.hop % hop:
                raise ValueError("synthesis windows need 4x overlap and a hop dividing the acoustic hop")
        if self.cep_causal + self.cep_anti >= self.synth_fft // 2 or self.noise_cep >= self.noise_fft // 2:
            raise ValueError("cepstrum orders must be well below half the synthesis FFT size")
        if min(self.encoder_layers, self.prosody_layers, self.acoustic_layers, self.kernel) < 1 or not self.kernel % 2:
            raise ValueError("layer counts must be positive and the kernel odd")
        if self.residual_fft and (self.residual_fft % self.hop or self.residual_fft < 2 * self.hop):
            raise ValueError("residual_fft must be 0 or a multiple of hop, at least twice the hop")
        if self.residual_layers < 0 or (self.residual_layers and not self.residual_fft):
            raise ValueError("residual_layers needs residual_fft")
        if self.mel_output and self.residual_fft:
            raise ValueError("the residual branch belongs to the source-filter head")
        if self.postnet_layers < 0 or (self.postnet_layers and not self.mel_output):
            raise ValueError("postnet_layers needs mel_output")
        if self.harmonic_comb and not self.mel_output:
            raise ValueError("harmonic_comb needs mel_output")
        if min(self.mel_scale, self.energy_scale) <= 0 or not 0 < self.harmonic_limit < 0.5:
            raise ValueError("invalid normalization scale or harmonic limit")

    OPTIONAL = ("residual_fft", "residual_layers", "mel_output", "postnet_layers", "harmonic_comb")     # left out while 0: older checkpoints stay identical

    def to_dict(self):
        value = asdict(self)
        for key in self.OPTIONAL:
            if not value[key]:
                del value[key]
        return value

    @classmethod
    def from_dict(cls, value):
        return cls(**{**value, "speakers": tuple(value["speakers"])})

    @property
    def fingerprint(self):
        return _digest(self.to_dict())

    @property
    def acoustic_config(self):
        """Settings that determine stored wave/mel/prosody tensors. Tokens and
        durations are versioned separately by the annotation layer."""
        fields = ("sample_rate", "hop", "n_fft", "n_mels", "f0_min", "f0_max")
        return {**{key: getattr(self, key) for key in fields}, "feature_version": 2,
                "pitch_reference_hz": 200, "log_floor": 1e-5}

    @property
    def acoustic_fingerprint(self):
        return _digest(self.acoustic_config)

    @property
    def legacy_feature_fingerprint(self):
        """Fingerprint written by the byte-token preparation (front end 2).

        Feature files carrying it hold compatible acoustics and STALE tokens;
        only the annotation step may read them, and it ignores their tokens.
        """
        fields = ("sample_rate", "hop", "n_fft", "n_mels", "f0_min", "f0_max", "speakers")
        return _digest({**{key: getattr(self, key) for key in fields}, "vocab_size": 259, "feature_version": 2,
                        "frontend_version": 2, "pitch_reference_hz": 200, "log_floor": 1e-5})
