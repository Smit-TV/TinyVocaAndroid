# Tiny Voca Fast for Android

An offline neural text-to-speech engine for Android, built on the small
[tiny-voca](https://github.com/n4ze3m/tiny-voca) voice models and their community forks. It works as
a system TTS engine, so screen readers such as TalkBack and any app that speaks can use it. It runs
entirely on the phone: text never leaves the device, and the network is used only to download voices.

## Features

**Voices and languages**
* 19 voice packages in English, Russian, French, Spanish, Dutch, Turkish, Sinhala, Luganda and Arabic
  (Modern Standard and Saudi), downloaded from Hugging Face from inside the app. Every voice has a
  sample you can listen to before you download it.
* Automatic language switching: each writing system (Latin, Cyrillic, Arabic, Sinhala) is read by its
  own voice, and you can choose which voice reads each one.
* Import your own tiny-voca voice as a zip (`model.onnx` + `model.json`).

**Reading text**
* Symbols: none, some, or all said by name, or left to the voice.
* Capital letters when moving by character: raise the pitch, say "capital", or nothing.
* Emoji read by their names (CLDR) or skipped.
* Common abbreviations (max, e.g., т.е., и т.д.) read in full or as written.
* Your own pronunciation dictionary: replacements with "match case" and "whole word only". They also
  apply to single characters, such as keys read aloud while typing.
* Open-source pronunciation dictionaries for English and Russian, each of which can be turned on or off
  (see [Licenses](#licenses)). A dictionary can fill in only the words the built-in dictionary lacks,
  or override it.

**Speed and sound**
* Speech up to 6x. Speed-up methods: Rubber Band (faster or finer engine), Sonic, a smooth WSOLA
  stretch, or the model alone.
* Low latency:
  * Long text starts speaking after its first sentence, and a long first sentence after its first clause.
  * Voices and their text front ends are warmed up when the engine starts.
* Processor: CPU, CPU with XNNPACK, or NPU through Android's Neural Networks API. A voice that can't run
  on the NPU falls back to the CPU automatically.
* A 5-band equalizer with presets (clarity, warm, bass, treble, small speaker, headphones) and a custom
  setting. It is off by default.

**Interface:** Jetpack Compose, in English and Russian, designed to be used with a screen reader.

## How it works

| Part | Where |
|---|---|
| App and TTS service (Kotlin, Jetpack Compose) | `app/src/main/java/org/tinyvoca/fast` |
| Text front ends: text to phoneme ids and stress (Python 3.14 through [Chaquopy](https://chaquo.com/chaquopy/)) | `app/src/main/python` |
| Voice models | ONNX Runtime for Android 1.32.0 |
| Phonemes for most languages | eSpeak NG 1.52.0, built for Android (`app/src/main/jniLibs`) |
| Speed-up | Rubber Band 4.0.0 and Sonic, in `libtvfspeed.so` (source: `native/speed/speed.cpp`) |
| Voice list, pinned to a Hugging Face revision with a SHA-256 for every file | `app/src/main/assets/catalog.json` |
| Pronunciation dictionaries (data only) | `app/src/main/assets/dictionaries` |
| Language front ends published with community models | `app/src/main/python/tvf/frontends` (sources in `SOURCES.md` there) |

## Security

The app runs third-party Python code (text front ends) and ONNX models, so:
* no code is ever downloaded, only data files with checked hashes;
* every risky line of bundled Python has been reviewed, and the build stops if a new one appears;
* a Python audit hook blocks network use, starting programs, loading foreign native libraries and
  writing outside the app's folders.

See [SECURITY.md](SECURITY.md) for details.

## Building

Requirements:
* JDK 17 or newer, and Gradle
* Android SDK (platform 36) and NDK
* Python 3 on the PC; Chaquopy uses it to build the Python part

Create `local.properties` with your SDK path:

```
sdk.dir=/path/to/Android/Sdk
```

Everything the app needs is in the repository, so it builds with Gradle directly:

```sh
gradle assembleRelease -Pabi=arm64-v8a   # phones
gradle assembleDebug   -Pabi=x86_64      # emulator
```

The release build is signed with the debug key, so it installs without a keystore. Install it with:

```sh
adb install -r app/build/outputs/apk/release/app-release.apk
```

Once installed, open the app, download a voice, and choose Tiny Voca Fast as the preferred engine in
Android's text-to-speech settings.

### Maintainer build (`scripts/build.sh`)

`scripts/build.sh` refreshes the bundled parts and then builds `dist/TinyVocaFast-<version>-arm64.apk`.
It needs the desktop version of Tiny Voca Fast (the Linda/NVDA add-on) installed at
`~/.config/linda/addons/tinyVocaFast`: the Python libraries, language front ends and voice catalog are
copied from there.

| Step | What it does |
|---|---|
| eSpeak NG | builds 1.52.0 for Android with the NDK (source downloaded into `native/`) |
| Python security audit | runs `scripts/audit_frontend.py` and compares it with `scripts/audit_reviewed.txt`; stops on any unreviewed line |
| `DICTIONARIES=1` | rebuilds the pronunciation dictionaries from their pinned sources with `scripts/make_dictionaries.py` (downloads about 1 GB once, into `build/`) |
| `VENV_PYTHON=/path/to/python` | regenerates the voice samples; needs a Python with onnxruntime, and ffmpeg |
| `ABI=x86_64` | builds for the emulator |

Other scripts in `scripts/`:
* `extra_packages.py` and `hf_packages.py`: define voices that aren't in the add-on, and pin their
  revisions and hashes.
* `make_catalog.py`: merges them into the catalog.

## Licenses

Tiny Voca Fast includes GPL-licensed components (Rubber Band, eSpeak NG, phonemizer, the Sinhala front
end), so the app as distributed (the APK) is covered by the **GNU GPL, version 3 or later**.

**Native libraries**

| Component | License |
|---|---|
| ONNX Runtime 1.32.0 | MIT |
| eSpeak NG 1.52.0 and its data | GPL-3.0-or-later |
| Rubber Band 4.0.0 | GPL-2.0-or-later |
| Sonic | Apache-2.0 |
| Chaquopy / Python 3.14 | MIT / PSF-2.0 |

**Python libraries**

| Component | License |
|---|---|
| numpy | BSD-3-Clause |
| phonemizer (fork) 3.3.2 | GPL-3.0-or-later |
| num2words 0.5.14 | LGPL |
| dizione, tiny-voca-ru, tiny-vanya (derived from tiny-voca) | Apache-2.0 |
| attrs | MIT |
| cloudpickle, joblib | BSD-3-Clause |
| typing-extensions | PSF-2.0 |
| CATT Arabic diacritizer (abjadai/catt) | Apache-2.0 |

**Language front ends** (`app/src/main/python/tvf/frontends`): Apache-2.0, except Sinhala (GPL-3.0).
See `SOURCES.md` in that folder.

**Voices** are downloaded, not bundled. Each keeps its own license, shown in the app and listed in
`catalog.json`:
* Most are Apache-2.0.
* Luganda weights are CC BY-SA 4.0.
* Sinhala is GPL-3.0.
* Tiny Vanya (Russian) is Dialogs OpenRAIL, which has use restrictions.

**Pronunciation dictionaries** (`app/src/main/assets/dictionaries`, attribution in `NOTICE.txt`)

| Dictionary | License |
|---|---|
| English: Montreal Forced Aligner US ARPA dictionary | CC BY 4.0 |
| English: Britfone | MIT |
| Russian: RUAccent | MIT |
| Russian: Wiktionary (via kaikki.org) | CC BY-SA 4.0 |
| Russian: OpenRussian | CC BY-SA 4.0 |

## Credits

The voice models are the work of the tiny-voca project by Muhammed Nazeem and of the community model
authors listed in `catalog.json` and `SOURCES.md`.
