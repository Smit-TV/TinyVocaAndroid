"""Tiny Voca Fast for Android: phonemizer imports dlinfo, but only needs it when the eSpeak library
was loaded by name. The app always gives the full path, so this is never used."""


class DLInfo:
    def __init__(self, library):
        raise OSError("dlinfo is not available on Android")
