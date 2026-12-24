"""Text front ends of the tiny-voca models in other languages, taken unchanged from each model's own
code (one folder per front end, see SOURCES.md), and loaded here each under its own package name.

Each was written as `tiny_voca/text.py` of its project: it picks its language from environment
variables at import time and runs the espeak-ng program. `load()` sets those variables only while
importing, and points the module's `subprocess` and `shutil` at espeakcli, which answers the same
call from the eSpeak NG library. Nothing in these modules runs a program or touches the network:
they were read for that before being added."""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
import threading
from pathlib import Path

from . import espeakcli

HERE = Path(__file__).parent
_lock = threading.Lock()
_loaded: dict[str, object] = {}

#: folder -> environment variables its text.py reads at import time
FORKS = {
	"ar": {},  # Tiny Voca Fast for Android: oddadmix/tiny-voca-arabic-v2.1 code/ (Apache-2.0); needs catt_tashkeel and the ar-diacritizer package
	"fr": {"TINY_VOCA_LANGUAGE": "fr", "TINY_VOCA_FRONTEND": "espeak"},
	"es": {"TINY_VOCA_LANGUAGE": "es", "TINY_VOCA_FRONTEND": "espeak"},
	"nl": {"TINY_VOCA_LANGUAGE": "nl", "TINY_VOCA_FRONTEND": "espeak"},
	"tr": {},
	"si": {"TINY_VOCA_LANGUAGE": "si", "TINY_VOCA_FRONTEND": "espeak"},
	"lg": {"TINY_VOCA_FRONTEND": "lug"},
	# Tiny Voca Fast for Android: more languages (SOURCES.md). A folder with adapter.py is used through it.
	"pt_br": {},
	"pt_pt": {"TINY_VOCA_FRONTEND": "pt"},
	"de": {"TINY_VOCA_FRONTEND": "de", "TINY_VOCA_DE_REVISION": "3"},
	"it": {},
	"gu": {"TINY_VOCA_FRONTEND": "gujarati"},
	"mg": {},
	"he": {"TINY_VOCA_FRONTEND": "renikud"},
	"zh": {},
	"sw": {},
	"fa": {},
	"vi": {},
	"ko": {},
	"ja": {},
	"uz": {},
	"ur": {},
	"el": {"TINY_VOCA_FRONTEND": "espeak"},
	"hi": {},
	"te": {},
	"pl": {"TINY_VOCA_FRONTEND": "wymowa"},
	"bn": {"TINY_VOCA_FRONTEND": "espeak", "TINY_VOCA_INVENTORY": str(HERE / "bn/inventory.json"), "TINY_VOCA_LEXICON": str(HERE / "bn/lexicon.json")},
	"sa": {},
	"ml": {},
	"be": {},
}

#: the folders whose adapter.py is what api.py uses
ADAPTED = {"pt_pt", "it", "gu", "mg", "he", "zh", "sw", "fa", "vi", "ko", "ja", "uz", "el", "hi", "te", "pl", "bn", "sa", "ml", "be"}


def load(folder: str):
	"""The front end's text module (imported once)."""
	env = FORKS[folder]
	with _lock:
		module = _loaded.get(folder)
		if module is not None:
			return module
		package = f"_tinyVocaFront_{folder}"
		spec = importlib.util.spec_from_file_location(package, HERE / folder / "__init__.py",
			submodule_search_locations=[str(HERE / folder)])
		sys.modules[package] = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(sys.modules[package])
		saved = {name: os.environ.get(name) for name in env}
		os.environ.update(env)
		try:
			module = importlib.import_module(package + (".adapter" if folder in ADAPTED else ".text"))
		finally:
			for name, value in saved.items():
				if value is None:
					os.environ.pop(name, None)
				else:
					os.environ[name] = value
		text = sys.modules.get(package + ".text")
		if hasattr(text, "subprocess"):
			text.subprocess = espeakcli.subprocess
			text.shutil = espeakcli.shutil
		_loaded[folder] = module
		return module
