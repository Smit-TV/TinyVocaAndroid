"""The voice arz of oddadmix's fork of eSpeak NG (written for Tiny Voca Fast for Android).

The published module runs the fork's program for each batch of words. Here the same code is a library of the app
(libespeak-arz.so), called for one word after another; its data is in the package arz-g2p."""
import ctypes
import os
import threading

_lock = threading.Lock()
_library = None


def start(data):
    """Load the library with the folder that has espeak-ng-data."""
    global _library
    with _lock:
        if _library is not None:
            return
        lib = ctypes.CDLL(os.environ["TVF_ESPEAK_ARZ_LIB"])
        lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_char_p), ctypes.c_int, ctypes.c_int]
        lib.espeak_TextToPhonemes.restype = ctypes.c_char_p
        lib.espeak_Synth.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int, ctypes.c_uint, ctypes.c_uint,
                                     ctypes.c_void_p, ctypes.c_void_p]
        if lib.espeak_Initialize(2, 0, os.fsencode(str(data)), 0x8000) < 0 or lib.espeak_SetVoiceByName(b"arz") != 0:  # 0x8000: never exit()
            raise RuntimeError("the Egyptian voice of eSpeak NG did not start")
        lib.espeak_Synth(b" \0", 2, 0, 1, 0, 1 | 0x100, None, None)  # text in [[ ]] is phonemes, as the program has it
        _library = lib


def phonemize_words(words):
    """IPA of single words (or the voice's multi-word lexicon phrases), aligned 1:1 with the input."""
    out = []
    for word in words:
        lines = []
        word = word.replace("\0", " ").strip()
        if word:
            with _lock:
                text = ctypes.c_char_p(word.encode("utf-8", "replace"))
                while text.value is not None:
                    lines.append((_library.espeak_TextToPhonemes(ctypes.byref(text), 1, 2) or b"").decode("utf-8", "replace"))
        out.append(" ".join(" ".join(lines).split()))
    return out
