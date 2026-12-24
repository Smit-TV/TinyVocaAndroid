# Tiny Voca Fast for Android

An offline neural text-to-speech engine for Android, built on the small
[tiny-voca](https://github.com/n4ze3m/tiny-voca) voice models and their community forks. It works as
a system TTS engine, so screen readers such as TalkBack and any app that speaks can use it. It runs
entirely on the phone: text never leaves the device, and the network is used only to download voices and their
samples.

## Features

**Voices and languages**
* 133 speakers in 32 languages (55 voice packages), downloaded from Hugging Face and GitHub from inside the app: English,
  Russian, French, Spanish, Dutch, Turkish, Sinhala, Luganda, Arabic (Modern Standard and Saudi), Portuguese
  (Brazil and Portugal), German, Italian, Gujarati, Hebrew, Chinese, Malagasy, Swahili, Persian, Vietnamese,
  Korean, Japanese, Uzbek, Greek, Polish, Urdu, Hindi, Telugu, Kazakh, Bengali, Sanskrit, Malayalam and Belarusian. Every voice has a sample you can listen to
  before you download it. Korean, Japanese and Belarusian need an up-to-date Android System WebView.
* Automatic language switching: each writing system (Latin, Cyrillic, Arabic, Chinese and so on) is read by its
  own voice, and you can choose which voice reads each one.
* Import your own tiny-voca voice as a zip (`model.onnx` + `model.json`).
* An imported Kazakh voice needs `"frontend": "kk"` in its `model.json`. With a Russian voice installed too,
  Kazakh and Russian sentences are told apart and each is read by its own voice.

**Reading text**
* Symbols: none, some, all or only the ones you choose said by name, or left to the voice. C++ is "C plus plus", and addresses are read with their dots.
* Capital letters when moving by character: raise the pitch, say "capital", or nothing.
* Emoji read by their names (CLDR) or skipped.
* English formulas read as they are said (7x, x^2, 3x - 5 = 10); can be turned off.
* Common abbreviations (max, e.g., т.е., и т.д.) read in full or as written.
* Your own pronunciation dictionary: replacements with "match case" and "whole word only". They also
  apply to single characters, such as keys read aloud while typing.
* Open-source pronunciation dictionaries for English and Russian, each of which can be turned on or off
  (see [Licenses](#licenses)). A dictionary can fill in only the words the built-in dictionary lacks,
  or override it.

**Speed and sound**
* Speech up to 6x. Speed-up methods: Sonic (the default), Rubber Band (faster or finer engine), a smooth WSOLA
  stretch, or the model alone.
* Low latency:
  * Long text starts speaking after its first sentence, and a long first sentence after its first clause.
  * Voices and their text front ends are warmed up when the engine starts.
* Processor: CPU, CPU with XNNPACK, or NPU through Android's Neural Networks API. A voice that can't run
  on the NPU falls back to the CPU automatically.
* A 5-band equalizer with presets (clarity, warm, bass, treble, small speaker, headphones) and a custom
  setting. It is off by default.

**Logs:** More options, Logs shows what the engine did and what went wrong, and shares it as a text file. The logs stay on
the phone until you share them, and never hold the text that was read.

**Interface:** Jetpack Compose, translated into every language it speaks (32 translations besides English), designed to be used with a screen reader.

## How it works

| Part | Where |
|---|---|
| App and TTS service (Kotlin, Jetpack Compose) | `app/src/main/java/org/tinyvoca/fast` |
| Text front ends: text to phoneme ids and stress (Python 3.14 through [Chaquopy](https://chaquo.com/chaquopy/)) | `app/src/main/python` |
| Korean, Japanese and a part of the Belarusian front end (JavaScript, run in Android's JavaScript sandbox) | `app/src/main/assets/js` |
| Voice models | ONNX Runtime for Android 1.32.0 |
| Phonemes for most languages | eSpeak NG 1.52.0, built for Android (`app/src/main/jniLibs`) |
| Speed-up | Rubber Band 4.0.0 and Sonic, in `libtvfspeed.so` (source: `native/speed/speed.cpp`) |
| Voice list, pinned to a revision with a SHA-256 for every file | `app/src/main/assets/catalog.json` |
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

The repository has everything the app needs: the desktop add-on is not required.

Requirements:
* Linux or macOS (the scripts are Bash; Gradle alone also works on Windows)
* JDK 17 or newer
* Android SDK with platform 36; the NDK is needed only to rebuild the native libraries
* Python 3.14 on the PC: Chaquopy uses it to build the Python part. If it isn't on `PATH` as
  `python3.14`, pass `-PbuildPython=/path/to/python3.14`.

Gradle itself is fetched by the wrapper (`./gradlew`, Gradle 9.9.3, with a checked hash).

### Quick build with Gradle

Tell Gradle where the SDK is, either with `ANDROID_HOME` or with a `local.properties` file:

```
sdk.dir=/path/to/Android/Sdk
```

Then build:

```sh
./gradlew assembleRelease -Pabi=arm64-v8a   # phones
./gradlew assembleDebug   -Pabi=x86_64      # emulator
```

This uses the prebuilt native libraries in `app/src/main/jniLibs`. The release build is signed with
the debug key, so it installs without a keystore. Install it with:

```sh
adb install -r app/build/outputs/apk/release/app-release.apk
```

Once installed, open the app, download a voice, and choose Tiny Voca Fast as the preferred engine in
Android's text-to-speech settings.

### Full build (`scripts/build.sh`)

```sh
scripts/build.sh                    # phones -> dist/TinyVocaFast-<version>-arm64.apk
ABI=x86_64 scripts/build.sh         # emulator
REBUILD_NATIVE=1 scripts/build.sh   # also rebuild the native libraries from source
```

It finds the SDK through `ANDROID_HOME`, `local.properties` or `~/Android/Sdk`, and then:

1. **Native libraries** (when missing, or with `REBUILD_NATIVE=1`): builds eSpeak NG 1.52.0 and
   `libtvfspeed.so` with the NDK. `libtvfspeed.so` is Rubber Band 4.0.0 and Sonic, built by
   `scripts/build_speed.sh`. Sources are downloaded into `native/` and checked against a pinned
   SHA-256 or git commit.
2. **Python checks:**
   * `scripts/verify_python.py` confirms the bundled libraries are byte-identical to their published
     packages.
   * `scripts/audit_frontend.py` lists every risky line of Python and must match
     `scripts/audit_reviewed.txt`, or the build stops.
3. **Catalog:** merges any change in `scripts/extra_catalog.json` into `assets/catalog.json`.
4. **APK:** builds it with the Gradle wrapper.

Optional steps:

| Option | What it does |
|---|---|
| `DICTIONARIES=1` | rebuilds the pronunciation dictionaries from their pinned sources with `scripts/make_dictionaries.py` (downloads about 1 GB once, into `build/`) |
| Desktop add-on installed (`ADDON`, default `~/.config/linda/addons/tinyVocaFast`) | refreshes the Python libraries, language front ends, eSpeak data and the base catalog from it |
| `VENV_PYTHON=/path/to/python` | regenerates the voice samples in `build/samples`; needs the add-on, a Python with onnxruntime, and ffmpeg |

Adding a voice:
* Define it in `scripts/extra_packages.py`.
* Run `scripts/hf_packages.py` to pin its revision and file hashes into `extra_catalog.json`.
* Run `scripts/build.sh`.

### Tests

No part of a text may be skipped. Three sets of tests see to it:

* `./gradlew testDebugUnitTest`: cutting a text into alphabets and sentences keeps all of it, quiet speech is raised, and with
  "all symbols" every sign is said, in every language and wherever it stands.
* `python3 tests/test_frontends.py VOICES [package ...]`: in every language, every word of the app's own texts and of
  some hard cases gives sounds, and a word that cannot be read does not take its sentence along. `VOICES` is a folder of
  unpacked voice packages; the start of the file says what else is needed.
* On a phone or emulator with voices installed (at least four packages for all of the tests):

  ```
  ./gradlew assembleDebug assembleDebugAndroidTest
  adb install -r -t app/build/outputs/apk/debug/app-debug.apk
  adb install -r -t app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
  adb shell am instrument -w org.tinyvoca.fast.test/androidx.test.runner.AndroidJUnitRunner
  ```

  Through Android's text-to-speech, a phrase that interrupts another is read; loading voices does not disturb one that is
  speaking; every installed voice says short phrases loud enough to hear, has sounds for words in Latin letters, and leaves out alphabets without a voice.
  (`connectedAndroidTest` would remove the app and its voices afterwards.)
  `StreamingOnPhoneTest` needs a voice that is made in parts (a zip with `model.onnx`, `decoder.onnx` and `model.json`) as
  `files/streaming*.zip` of the app (one or more), and is skipped without it.
  `SpeedOnPhoneTest` downloads an English and a Russian voice if they are not there, and writes to the log how long they
  take to load and phrases to be heard the first and the second time (`adb logcat -s TinyVocaTime | grep SPEED`).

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
| pypinyin | MIT |
| CATT Arabic diacritizer (abjadai/catt) | Apache-2.0 |

**Language front ends** (`app/src/main/python/tvf/frontends`, `app/src/main/assets/js`): Apache-2.0, except
Sinhala (GPL-3.0), Belarusian (LGPL-3.0, BelVoice and BelG2P), the Chinese word splitter (jieba, MIT), and two data tables: Portuguese spelling (MPL-1.1) and
Italian pronunciations from Wiktionary (CC BY-SA 4.0). See `SOURCES.md` and `licenses/` in that folder.

**Voices** are downloaded, not bundled. Each keeps its own license, shown in the app and listed in
`catalog.json`:
* Most are Apache-2.0.
* Luganda, Gujarati and Swahili weights are CC BY-SA 4.0; Persian is CC BY 4.0.
* Sinhala is GPL-3.0.
* Greek, Hindi and Kazakh are CC BY 4.0 (Kazakh: trained on KazakhTTS by ISSAI), Polish is OpenMDW-1.1. The Uzbek, Greek, Polish, Urdu, Hindi and Telugu authors
  publish PyTorch weights; the ONNX copies are on this project's `voices` branch, with the samples of all voices.
* Belarusian: the seven voices of SmallBE are MIT; the two of SmallBE Advanced are CC BY-NC 4.0, not for commercial use. Their dictionaries are LGPL-3.0.
* Tiny Vanya (Russian) is Dialogs OpenRAIL, which has use restrictions.
* The HD voices Jessica and Adam are Apache-2.0 (trained on speech made with Kokoro-82M), Raya and Iseke CC BY 4.0 (KazakhTTS by ISSAI).
* Emma and Phoebe have no license granted and are for personal use only: they were fine-tuned on synthetic speech from
  Microsoft's voices (not affiliated with Microsoft). They are in [tinyvoca-extra-voices](https://github.com/Smit-TV/tinyvoca-extra-voices).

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
