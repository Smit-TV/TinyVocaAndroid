# Security review of the voices and text front ends

Tiny Voca Fast runs third-party code: Python text front ends (three of them wholly or partly JavaScript) and ONNX models from Hugging Face and GitHub.
Every language is checked before it goes into the catalog. The checks are repeated on every build.

## 1. What can be downloaded
* `assets/catalog.json` lists every package: Hugging Face or GitHub repo, **pinned revision** (a commit
  or a release, not `main`), and each file's size and SHA-256. The Kotlin downloader rejects a file whose hash differs,
  so a repo owner cannot swap a model after review. Only data files are downloaded (`.onnx`, `.json`,
  dictionaries); **no code is ever downloaded**. All Python code is inside the APK.
* Imported zips: only `model.onnx` and `model.json` are taken from the zip; nothing is run.

## 2. ONNX models (scripts in build/, result 2026-12-19)
All 21 models (19 voices, the 2 parts of the Arabic diacritizer): only standard `ai.onnx` operators
(opset 11/17), no custom-operator domains, no model-local functions, no external-data references
(which could point at other files). Inputs are the standard tiny-voca set (Vanya: + `pitch_offset`;
CATT: its encoder/decoder tensors). An ONNX graph cannot run code or open the network.

## 3. Python code in the APK
* Libraries (attrs, cloudpickle, joblib, num2words, phonemizer-fork, dizione, tiny-voca-ru,
  tiny-vanya, typing-extensions, pypinyin): every file checked against the SHA-256 in its pip `RECORD`:
  **byte-identical to the published packages**. The only changed file is our `espeakng_loader` stand-in.
* Training/export/test code (tiny_vanya train/export/teacher…, tiny_voca_ru export/infer, joblib
  tests) is **left out** of the APK.
* `scripts/audit_frontend.py` lists every line that touches the network, runs programs, evaluates
  code, unpickles, loads native libraries, writes files or reads the environment.
  The reviewed list is `scripts/audit_reviewed.txt`. **The build stops** if any new line appears,
  for example after an upstream update.
  Findings:
  * fr/es/nl/si/lg front ends call `subprocess.run(espeak-ng …)`; the loader replaces their
    `subprocess` with `espeakcli`, which only calls the bundled eSpeak NG library.
  * tr front end and phonemizer: `ctypes` loads the bundled libespeak-ng only.
  * tiny_voca_ru `hf_hub_download`: only for `stress="full"` / export; the app uses `stress="lite"`,
    and huggingface_hub is not in the APK.
  * attrs / typing_extensions `eval`/`compile`: attrs generates its own class methods from fixed
    templates, and typing_extensions evaluates annotation strings in the code. Never text being read.
  * joblib/cloudpickle pickling and process start: only for parallel jobs (n_jobs > 1), never used.
  * tiny_vanya bilingual: unpacks its G2P model into a temp folder of the app.
  * Arabic (oddadmix/tiny-voca-arabic-v2.1 `code/`): pure Python (re, unicodedata, hashlib, json).
    Its `TINY_VOCA_DIACRITIZED` cache variable is never set by the app.
  * CATT diacritizer (abjadai/catt, from Messam174's repo): its **model downloader was removed**
    (`_download_models` now raises). The models come as the pinned `ar-diacritizer` package.
    The tqdm progress bar was removed as well.
  * The languages added on 2026-12-22 (pt, de, it, gu, he, zh, mg, sw, fa, vi, uz, ur, el, hi, te, pl): text
    rules and tables only. de, el, gu, pt_br, pt_pt call espeak-ng the same way as fr, through `espeakcli`.
    The Hebrew downloads and second reading method were removed. pt_pt's `__import__("os")` only finds its own
    folder. zh opens its own word list for reading. pypinyin's `tools` and PyInstaller hook are never run.

### JavaScript (Korean, Japanese, Belarusian)
`assets/js/{ko,ja}` are the published files, unchanged, and `assets/js/be` is BelG2P as published, inside a function of ours; read for eval, dynamic code, network, storage and
module loading (none), and first run only in a sandbox without network. In the app they run in Android's
JavaScriptSandbox: a separate isolated process of the system WebView, with no network, no files and no access to
the app. Text goes in and a list of numbers comes back, which is all the app reads.

### Imported and converted voices
Voices published only as PyTorch weights (uz, el, pl, ur, hi, te) were loaded on the PC with
`weights_only=True` in a sandbox without network and converted to plain ONNX. The app downloads those copies from this
project's `voices` branch, pinned to one commit. The samples are there too, checked against `assets/samples.json`.

## 4. Runtime guard (`tvf/guard.py`)
Installed with `sys.addaudithook` before any front end is imported. Audit hooks cannot be removed.
Inside the app's Python it blocks:
* all network use (socket, http, urllib…);
* starting programs (subprocess, os.system, exec, spawn, fork);
* loading native libraries other than eSpeak NG and libc;
* writing, deleting or renaming files outside the app's own folders.
Tested on the PC: all 19 voice packages read text with nothing blocked; socket, subprocess,
os.system, a foreign .so, urllib, and writing/deleting outside the allowed folder were all blocked.
Android itself also sandboxes the app (own UID, no access to other apps' data).

## 5. Pronunciation dictionaries (Settings > Pronunciation dictionaries)
Extra open-source dictionaries for English and Russian, all **data only** (words and
pronunciations). `scripts/make_dictionaries.py` downloads each source at a pinned revision, checks
its SHA-256 (kaikki.org publishes no dated extract: its hash is recorded in `index.json`), converts it
to the front end's notation and writes `assets/dictionaries/<id>.tvd`, which ships in the APK.
Nothing is downloaded by the app. On first use the file is copied to the app's files and checked
against the SHA-256 in `index.json`. `tvf/lexicon.py` only reads it: `struct`, `zlib`, `bisect`, and a
binary search over sorted blocks (no pickle, no eval, no writing). A pronunciation that is not in the
model's phone inventory is skipped, so a dictionary can never make the model see an unknown symbol.

| id | source | licence |
|---|---|---|
| en-mfa | Montreal Forced Aligner english_us_arpa v3.0.0 (mfa-models 9cbc4c9) | CC BY 4.0 |
| en-britfone | Britfone 3.0.1 (1062be1) | MIT |
| ru-ruaccent | RUAccent accents.json.gz (ruaccent/accentuator b78ae5e) | MIT |
| ru-wiktionary | Wiktionary via kaikki.org (wiktextract) | CC BY-SA 4.0 |
| ru-openrussian | openrussian.org via Badestrand/russian-dictionary (50e210c) | CC BY-SA 4.0 |

## Not added
Repos without an ONNX model with the standard inputs, or whose front end needs packages that cannot
be reviewed or run on Android (torch, transformers, pyopenjtalk…): see `tvf/frontends/SOURCES.md`.
