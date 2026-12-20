"""Question intonation guard for two-stage models (v0.2).

Russian yes/no questions without "ли" (intonation contour IK-3) rise on the stressed syllable of their focus word
and fall after it. The model usually does this, but on some word combinations it reads the question as a
statement ("Встречу перенесли на 15:30 — вы успеете?" in the male voice). The graph takes a per-token pitch offset
(``pitch_offset``) and returns its frame pitch (``prosody``), so after synthesis the guard checks the rise on the
focus syllable and, when it is too small, moves the pitch there and synthesizes once more. The decoder follows the
pitch it is given (it was trained on recorded pitch), so the mel and its harmonics follow the new contour.

Focus: the word marked "^" in the text (``Ты купил ^хлеб?``) or else the last stressed word of the question. The
guard only adds a rise where the model has none: pulling the words after a "^" down made the female voice worse
than no markup at all (user, 27.11), so a "^" on a word that already rises leaves the audio as it was.

tinyvanya-intonation.mjs in web/ is the same logic for the browser; tests/web checks both against each other.
"""
import math
import re

SEMITONE = math.log(2) / 12           # log F0 units of the prosody output
MIN_RISE = 3.0                        # semitones above the voiced median on the focus syllable that sound like a question
TARGET_RISE = 6.0                     # what the guard aims for when the model fell short (teacher takes: +5.6…+6.4)
_WH = re.compile(r"^(?:а |и |но |ну |да |так )?(?:кто|кого|кому|кем|ком|что|чего|чему|чем|где|куда|откуда|когда|почему|"
                 r"зачем|отчего|как|какой|какая|какое|какие|каким|какую|каких|какого|какому|сколько|чей|чья|чьё|чьи|"
                 r"каков|который|которая|которое|которые)\b")


def question_kind(text):
    """"yes_no", "wh", "li" or None (not a question). Same rule as the corpus question selection (stage C)."""
    t = text.strip().lower().replace("^", "").replace("+", "")
    if not t.rstrip("\"'»”)").endswith("?"):
        return None
    return "wh" if _WH.search(t) else "li" if re.search(r"(?<![а-яё])ли(?![а-яё])", t) else "yes_no"


def focus_token(phones):
    """Token index of the stressed vowel the question rise belongs on, or None."""
    words = list(phones.words)
    if not words:
        return None
    order = [phones.focus] if phones.focus is not None else list(range(len(words) - 1, -1, -1))
    for w in order:
        start, end = words[w]
        stressed = [i for i in range(start, end) if phones.stress[i] == 1]
        if stressed:
            return stressed[-1] if phones.focus is None else stressed[0]
    return None


def _frames(durations):
    starts, at = [], 0
    for d in durations:
        starts.append(at)
        at += int(d)
    return starts


def correction(phones, durations, prosody, focus=None):
    """Per-token pitch offset (log F0) that makes a yes/no question rise on its focus syllable, or None when the
    synthesized pitch already does. ``durations`` [N] frames per token, ``prosody`` [T][2] (pitch, voicing)."""
    target = focus_token(phones) if focus is None else focus
    if target is None:
        return None
    starts = _frames(durations)
    voiced = [p for p, v in prosody if v > 0.5]
    if len(voiced) < 5:
        return None
    median = sorted(voiced)[len(voiced) // 2]

    def token_pitch(i):
        frames = prosody[starts[i]:starts[i] + int(durations[i])]
        values = [p for p, v in frames if v > 0.5]
        return values

    # The rise region: the focus syllable to the end of its word. The teacher, like the model when it gets the
    # question right, keeps the pitch up over the syllables after the stress.
    word_end = next(end for start, end in phones.words if start <= target < end)
    region = range(target, word_end)
    here = [p for i in region for p in token_pitch(i)]
    if not here:
        return None
    rise = (max(here) - median) / SEMITONE
    offset = [0.0] * len(phones.ids)
    changed = False
    if rise < MIN_RISE:
        for i in region:
            offset[i] = (TARGET_RISE - rise) * SEMITONE
        changed = True
    return offset if changed else None


def guarded(text, phones, run):
    """Synthesize ``phones`` with ``run(offset) -> (audio, durations, prosody)`` (offset None = the model's own
    pitch) and, for a yes/no question whose focus does not rise, once more with the correcting offset."""
    audio, durations, prosody = run(None)
    if question_kind(text) != "yes_no" or prosody is None:
        return audio, durations
    offset = correction(phones, durations, prosody)
    if offset is None:
        return audio, durations
    audio, durations, _ = run(offset)
    return audio, durations
