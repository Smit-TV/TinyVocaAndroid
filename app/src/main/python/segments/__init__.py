"""Stand-in for the `segments` package. phonemizer imports it for its "segments" backend, which this
add-on never uses (Tiny Vanya speaks through the eSpeak backend), so only the names it touches at
import time exist here."""
__version__ = "0.0.0"


class _Unavailable:
	def __init__(self, *args, **kwargs):
		raise RuntimeError("the segments backend is not available in this add-on")


class Tokenizer(_Unavailable):
	pass


class Profile(_Unavailable):
	pass
