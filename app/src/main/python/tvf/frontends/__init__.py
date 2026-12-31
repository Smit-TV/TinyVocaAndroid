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
_lock = threading.RLock()  # a front end may load another one
_loaded: dict[str, object] = {}

#: folder -> environment variables its text.py reads at import time
FORKS = {
	"ar": {},  # Tiny Voca Fast for Android: oddadmix/tiny-voca-arabic-v2.1 code/ (Apache-2.0); needs catt_tashkeel and the ar-diacritizer package
	"ar_sa": {},  # Saudi and Levantine: English words by the English front end (api.py), French ones by eSpeak NG
	"ar_lv": {},
	"fr": {"TINY_VOCA_LANGUAGE": "fr", "TINY_VOCA_FRONTEND": "espeak"},
	"es": {"TINY_VOCA_LANGUAGE": "es", "TINY_VOCA_FRONTEND": "espeak"},
	"es_mv": {"MINI_VOZ_ACCENT": "es"},
	"fr_ym": {},
	"nl": {"TINY_VOCA_LANGUAGE": "nl", "TINY_VOCA_FRONTEND": "espeak"},
	"tr": {},
	"tr_cl": {},
	"si": {"TINY_VOCA_LANGUAGE": "si", "TINY_VOCA_FRONTEND": "espeak"},
	"lg": {"TINY_VOCA_FRONTEND": "lug"},
	# Tiny Voca Fast for Android: more languages (SOURCES.md). A folder with adapter.py is used through it.
	"pt_br": {},
	"pt_bc": {},
	"pt_sf": {},
	"pt_pt": {"TINY_VOCA_FRONTEND": "pt"},
	"de_kf": {},
	"de": {"TINY_VOCA_FRONTEND": "de", "TINY_VOCA_DE_REVISION": "3"},
	"it": {},
	"gu": {"TINY_VOCA_FRONTEND": "gujarati"},
	"mg": {},
	"he": {"TINY_VOCA_FRONTEND": "renikud"},
	"zh": {},
	"sw": {},
	"fa": {},
	"fa_od": {},
	"vi": {},
	"ko": {},
	"ja": {},
	"uz": {},
	"uz_na": {},
	"uz_ga": {},  # Gapiring Nano: letters, words as uz_na
	"ur": {},
	"ur_v2": {},  # tiny-voca-urdu-v2: ur with word spacing, some words of its own and nasal endings
	"el": {"TINY_VOCA_FRONTEND": "espeak"},
	"hi": {},
	"te": {},
	"pl": {"TINY_VOCA_FRONTEND": "wymowa"},
	"bn": {"TINY_VOCA_FRONTEND": "espeak", "TINY_VOCA_INVENTORY": str(HERE / "bn/inventory.json"), "TINY_VOCA_LEXICON": str(HERE / "bn/lexicon.json")},
	"sa": {},
	"ml": {},
	"be": {},
	# seven voices of one model, through indic/ (Tamil, Kannada, Marathi, Punjabi, Odia, Sindhi, Manipuri)
	**{language: {} for language in ("ta", "kn", "mr", "pa", "or", "sd", "mni")},
	"ar_ab": {},
	"ar_cs": {},  # Modern Standard Arabic with English words, as ar_sa
	"arz": {},  # Egyptian with English words; its eSpeak NG voice (libespeak-arz.so) and lexicon are the package arz-g2p
	"es_al": {},
	"zh_so": {"TINY_VOCA_FRONTEND": "zh"},  # three more Chinese ones, through zh/ for all but characters
	"zh_wa": {},
	"zh_al": {},
	"tr_ze": {},
	"it_lc": {"TINY_VOCA_FRONTEND": "espeak"},
	"ja_ch": {},  # chibi-tts; its reading model is the package ja-yomi
	"ja_ga": {},  # tiny-voca-ja, with the readings of ja_ch
	"ja_ms": {},  # Mean-Style Tiny-VOCA, the same
	"da": {},  # Danish; its dictionary and reading model are the package da-g2p
	"de_ap": {"TINY_VOCA_FRONTEND": "espeak"},
	"de_er": {},  # de_kf with Austrian sounds
	"de_at": {},  # de_ap with the Austrian readings
	"de_fr": {},  # Fraunhofer IEM's German voices: text as de_ap, readings of the package de-words
	"ckb": {},  # Sorani: numbers and signs by kurdish/, sounds by AsoSoft's converter
	"ku": {},  # Badini, through ckb/
	"ar_jt": {},
	"bg": {},
	**{language + "_ha": {} for language in ("bn", "gu", "hi", "ml")},  # four very small voices, through hansda/
	"fi": {"TINY_VOCA_FRONTEND": "espeak"},
	"zh_fx": {},
	"zh_po": {},
	"ur_ro": {},  # a model for Urdu in Latin letters, through ur/ for text in Urdu ones
	"es_la": {},  # Latin American, words as es_al
	"es_lt": {},  # Latin American sounds for the voices of es
	"bn_sh": {},
	"zh_mx": {},  # Chinese with English words, by zh, zh_al and the English front end
	"ar_hb": {},  # Modern Standard Arabic, vowel marks and numbers as ar_ab
	"ar_hd": {},  # Classical Arabic, vowel marks and numbers as ar_ab
	"es_mx": {},  # Mexican, words as es_al
	"id": {},  # Indonesian
	"th": {},  # Thai; its list of words comes with the voice
	"zh_cz": {},  # chibi-zh, through zh_yq/
	"ml_ja": {},  # Malayalam, Jahnavi
	"zh_mi": {},  # Mili, through zh_yq/
	"ne": {},  # Nepali, Sakhiya
	"ne_bi": {},  # Nepali and English, through ne/
	"zh_yq": {},  # chibi-cn-tts; words, numbers and signs by zh
	# the voices of aula-voice, through aula/
	"en_au": {},
	"en_em": {},  # words as en_au, sounds of Kokoro
	"es_au": {},  # words as es_al
	"pt_au": {},  # words as pt_sf
	# the voices of small_tts, through small/ (Russian: ../small_ru.py; English: the app's own front end)
	**{folder: {} for folder in ("sr", "es_sm", "fr_sm", "de_sm", "ar_sm", "zh_sm")},
	"nl_dm": {"TINY_VOCA_LANG": "nl", "TINY_VOCA_FRONTEND": "espeak"},
}

#: the folders whose adapter.py is what api.py uses
ADAPTED = {"ne", "ne_bi", "zh_mi", "ml_ja", "id", "th", "zh_cz", "ku", "uz_ga", "sr", "es_sm", "fr_sm", "de_sm", "ar_sm", "zh_sm", "en_au", "en_em", "es_au", "pt_au", "ar_hd", "es_mx", "zh_yq", "es_la", "es_lt", "bn_sh", "zh_mx", "ar_hb", "bn_ha", "gu_ha", "hi_ha", "ml_ha", "bg", "fi", "ar_jt", "zh_fx", "zh_po", "ur_ro", "nl_dm", "arz", "ja_ga", "ja_ms", "ja_ch", "de_fr", "da", "es_al", "zh_so", "zh_wa", "zh_al", "ar_ab", "de_er", "tr_ze", "it_lc", "de_ap", "de_at", "ckb", "de_kf", "fa_od", "uz_na", "tr_cl", "pt_bc", "pt_sf", "pt_pt", "it", "gu", "mg", "he", "zh", "sw", "fa", "vi", "ko", "ja", "uz", "el", "hi", "te", "pl", "bn", "sa", "ml", "be", "ta", "kn", "mr", "pa", "or", "sd", "mni"}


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
		if folder.startswith("zh"):
			from . import chinese_words
			chinese_words.teach()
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


def loaded() -> list:
	return list(_loaded.values())
