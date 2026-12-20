"""Stand-ins for the `subprocess` and `shutil` modules of the tiny-voca text front ends.

The front ends run the espeak-ng program (`espeak-ng -q --ipa --sep=_ -v VOICE --stdin`). Linda has no
such program to rely on, so the same call goes to the eSpeak NG library shipped with the add-on
(espeakng-loader, 1.52.0, the version the models were trained with), through phonemizer's wrapper,
which loads its own copy of the library and so never touches Linda's own eSpeak."""

from __future__ import annotations

import threading
from types import SimpleNamespace

_lock = threading.Lock()
_wrappers: dict[str, object] = {}


def _wrapper(voice: str):
	wrapper = _wrappers.get(voice)
	if wrapper is None:
		import espeakng_loader
		from phonemizer.backend.espeak.wrapper import EspeakWrapper
		EspeakWrapper.set_library(espeakng_loader.get_library_path())
		EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
		wrapper = EspeakWrapper()
		wrapper.set_voice(voice)
		_wrappers[voice] = wrapper
	return wrapper


def ipa(text: str, voice: str) -> str:
	"""What `espeak-ng -q --ipa --sep=_ -v VOICE` prints for `text` (words split by spaces)."""
	with _lock:
		return _wrapper(voice).text_to_phonemes(text)


def version() -> str:
	with _lock:
		return "eSpeak NG text-to-speech: " + ".".join(map(str, _wrapper("en-us").version))


def _run(args, input=None, **_kwargs):
	args = list(args)
	if "--version" in args:
		return SimpleNamespace(stdout=version() + "\n", returncode=0)
	if "--ipa" not in args or "--sep=_" not in args or "--stdin" not in args:
		raise RuntimeError(f"unsupported espeak-ng call: {args}")
	voice = args[args.index("-v") + 1]
	text = input if isinstance(input, str) else (input or b"").decode("utf-8")
	return SimpleNamespace(stdout=ipa(text, voice) + "\n", returncode=0)


subprocess = SimpleNamespace(run=_run, PIPE=-1, CalledProcessError=RuntimeError, TimeoutExpired=RuntimeError)
shutil = SimpleNamespace(which=lambda name: "espeak-ng" if name == "espeak-ng" else None)
