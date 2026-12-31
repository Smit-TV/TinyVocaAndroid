# Tiny Voca Fast for Android

An offline neural text-to-speech engine for Android, built on the small
[tiny-voca](https://github.com/n4ze3m/tiny-voca) voice models and their community forks. It works as
a system TTS engine, so screen readers such as TalkBack and any app that speaks can use it. It runs
entirely on the phone: text never leaves the device, and the network is used only to download voices and their
samples, and to look on this repository's page for a newer version and new voices.

## Features

**Voices and languages**
* 874 speakers in 48 languages (256 voice packages), downloaded from Hugging Face and GitHub from inside the app: English,
  Russian, French, Spanish, Dutch, Turkish, Sinhala, Luganda, Arabic (Modern Standard, Saudi, Egyptian and Levantine), Portuguese
  (Brazil and Portugal), German, Italian, Gujarati, Hebrew, Chinese, Malagasy, Swahili, Persian, Vietnamese,
  Korean, Japanese, Uzbek, Greek, Polish, Urdu, Hindi, Telugu, Kazakh, Bengali, Sanskrit, Malayalam, Belarusian, Danish, Finnish, Bulgarian, Serbian,
  Tamil, Kannada, Marathi, Punjabi, Odia, Sindhi (in Devanagari), Manipuri (in Meetei Mayek), Kurdish (Sorani and Badini), Indonesian, Thai, and Nepali. Every voice has a sample you can listen to
  before you download it. Korean, Belarusian and the Japanese voices of pocket-voices need an up-to-date Android System WebView.
* Automatic language switching: each writing system (Latin, Cyrillic, Arabic, Chinese and so on) is read by its
  own voice, and you can choose which voice reads each one.
* A voice of their own for numbers, for emoji, for symbols, and for single letters of each alphabet.
* Languages with the same alphabet told apart (Russian and Kazakh, English and German), each read by its own voice. Off by default. How sure the app has to be is set apart for single words and longer text. It uses the model of
  [MediaPipe's language detector](https://huggingface.co/litert-community/MediaPipe-LanguageDetector) (Google, Apache-2.0; one download of 315 KB) without its library, so nothing is sent to Google.
* Use only voices I assigned: a setting that keeps every other installed voice from being chosen automatically.
* Tap a voice in the list to give it its own volume, pitch, inflection (how much the pitch moves, for the voices that can change it) and speech rate, or to make it the default voice of its alphabet.
* Smoother sound for any ordinary voice with [Vocos](https://github.com/gemelo-ai/vocos), a switch in its settings, or one switch for all voices in the sound settings. It is one 19 MB download for all voices, and
  costs battery and a little time before speech. The HD voices have it already.
* Search voices by name or language, and filter them by language with region, gender and what is installed.
* Import your own tiny-voca voice as a zip (`model.onnx` + `model.json`).
* An imported Kazakh voice needs `"frontend": "kk"` in its `model.json`. With a Russian voice installed too,
  Kazakh and Russian sentences are told apart and each is read by its own voice.

**Reading text**
* Symbols: none, some, all or only the ones you choose said by name, or left to the voice. C++ is "C plus plus", and addresses are read with their dots.
* Capital letters when moving by character: raise the pitch, say "capital", or nothing.
* Emoji read by their names (CLDR) or skipped.
* Repeated symbols and emoji counted: five backslashes in a row are "5 backslash"; can be turned off.
* Formulas read as they are said (7x, x^2, 3x - 5 = 10), in the language of the voice; can be turned off.
* Common abbreviations (max, e.g., т.е., и т.д.) read in full or as written.
* Your own pronunciation dictionary: replacements with "match case" and "whole word only". They also
  apply to single characters, such as keys read aloud while typing.
* New voices appear without a new version of the app: it reads a list published on this repository's `voices` branch (`voices.json`, made by
  `scripts/publish_list.py`; data only, every file with its SHA-256). A voice that needs newer code than the app has is not shown.
* "Check for updates" in About, and the same check when the main screen opens (at most once an hour). Nothing is installed by itself.
* Pronunciation dictionaries for 33 languages, downloaded and removed one by one in Settings: words of the language that its
  voices would say wrong, and English words and names as the voices of another language should say them (see [Licenses](#licenses)). One of them can be the default of
  its language; the others fill in the words it lacks.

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

**Interface:** Jetpack Compose, translated into 38 languages besides English, designed to be used with a screen reader.

## How it works

| Part | Where |
|---|---|
| App and TTS service (Kotlin, Jetpack Compose) | `app/src/main/java/org/tinyvoca/fast` |
| Text front ends: text to phoneme ids and stress (Python 3.14 through [Chaquopy](https://chaquo.com/chaquopy/)) | `app/src/main/python` |
| Korean, Japanese and a part of the Belarusian front end (JavaScript, run in Android's JavaScript sandbox) | `app/src/main/assets/js` |
| Voice models | ONNX Runtime for Android 1.32.0 |
| Phonemes for most languages | eSpeak NG 1.52.0, built for Android (`app/src/main/jniLibs`) |
| Phonemes for Egyptian Arabic | oddadmix's fork of eSpeak NG (`libespeak-arz.so`); its data comes with the voice |
| Speed-up | Rubber Band 4.0.0 and Sonic, in `libtvfspeed.so` (source: `native/speed/speed.cpp`) |
| Voice list, pinned to a revision with a SHA-256 for every file | `app/src/main/assets/catalog.json` |
| List of the pronunciation dictionaries; the files are in [TinyVocaResources](https://github.com/Smit-TV/TinyVocaResources) | `app/src/main/assets/dictionaries/index.json` |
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
* Copy its files to a release of TinyVocaResources and run `scripts/use_resources.py`, which points the catalog there when the SHA-256 is equal.
* Run `scripts/voice_gains.py` (its start says how) so that the voice is about as loud as the others.
* Run `scripts/build.sh`.

### Tests

No part of a text may be skipped. These tests see to it:

* `./gradlew testDebugUnitTest`: cutting a text into alphabets and sentences keeps all of it, quiet speech is raised, and with
  "all symbols" every sign is said, in every language and wherever it stands.
* `python3 tests/test_frontends.py VOICES [package ...]`: in every language, every word of the app's own texts and of
  some hard cases gives sounds, and a word that cannot be read does not take its sentence along. `VOICES` is a folder of
  unpacked voice packages; the start of the file says what else is needed.
* `python3 tests/test_math_words.py VOICES`: formulas and Greek letters are said in the words of each language.
* On a phone or emulator with voices installed (at least four packages for all of the tests):

  ```
  ./gradlew assembleDebug assembleDebugAndroidTest
  adb install -r -t app/build/outputs/apk/debug/app-debug.apk
  adb install -r -t app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
  adb shell am instrument -w org.tinyvoca.fast.test/androidx.test.runner.AndroidJUnitRunner
  ```

  Through Android's text-to-speech, a phrase that interrupts another is read; loading voices does not disturb one that is
  speaking; every installed voice says short phrases loud enough to hear, is about as loud as the others, keeps its own volume, pitch, inflection and rate, reads very slow speech to the end, has sounds for words in Latin letters, and leaves out alphabets without a voice.
  (`connectedAndroidTest` would remove the app and its voices afterwards.)
  `RealUseTest` interrupts phrases at random while voices are added and removed; `DownloadTest` cancels a stuck download.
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
| eSpeak NG, fork by oddadmix with an Egyptian voice (sources: `espeak-ng-arz.tar.gz` of [the model's page](https://huggingface.co/oddadmix/tiny-voca-neural-egyptian-code-switching), fetched by `scripts/build.sh`) | GPL-3.0-or-later |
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
Sinhala (GPL-3.0), Nepali (GPL-2.0-or-later, Nikit Hamal), Belarusian (LGPL-3.0, BelVoice and BelG2P), the Chinese word splitter (jieba, MIT), and two data tables: Portuguese spelling (MPL-1.1) and
Italian pronunciations from Wiktionary (CC BY-SA 4.0). The front end of the seven Indian languages is CC BY 4.0 (RL10x), with rules of Epitran and
number words of indic-numtowords (both MIT). See `SOURCES.md` and `licenses/` in that folder.

**Voices** are downloaded, not bundled. Each keeps its own license, shown in the app and listed in
`catalog.json`:
* Most are Apache-2.0.
* Luganda, Gujarati and Swahili weights are CC BY-SA 4.0; the Persian voice Tiny Ava is CC BY 4.0.
* Sinhala is GPL-3.0.
* Greek, Hindi and Kazakh are CC BY 4.0 (Kazakh: trained on KazakhTTS by ISSAI), and so are the German Kartoffel voices (Sebastian Bodza), the Austrian Erdapfel ones made from them (apptor), the Brazilian
  Portuguese ones of SemFence (Gustavo Toledo), and the French voice SW, made from the SIWIS corpus.
* Tamil, Kannada, Marathi, Punjabi, Odia, Sindhi and Manipuri are one model by RL10x, CC BY 4.0, trained on the Rasa recordings of AI4Bharat (CC BY 4.0).
* Kurdish (Sorani): trained by this project from the Persian Tiny Voca (oddadmix, Apache-2.0) and the 62 minutes of the AsoSoft TTS Speech Corpus, whose
  description allows research and non-commercial use: the voice is free and not for sale.
* Kurdish (Badini): trained by this project from the recordings of BadiniSpeechNLP/badini-asr-benchmark (Mohammadamini et al. 2026), CC BY-NC-ND 4.0, not for commercial use.
* John and Anastasia (English), Денис and Настя (Russian): free license, for non-commercial use only. Source: VoxCPM2, trained by Smit TV; synthetic voices, not real people.
  Based on tiny-voca (n4ze3m) and tiny-voca-ru (egnch), both Apache-2.0.
* Thai (Xajja TTS by the Xajja TTS project, https://huggingface.co/Eggchad/xajja-tts), a synthetic voice, is Apache-2.0; its list of words, adapted from
  Wiktionary (by its contributors) and FastThaiG2P, is CC BY-SA 4.0. The Thai voices Kangwan and Anu (Xajja 1 by Eggchad, https://huggingface.co/Eggchad/xajja-1-kangwan
  and https://huggingface.co/Eggchad/xajja-1-anu), synthetic too, are Apache-2.0 and use the same list of words.
* **Voice by Sakhiya** (https://github.com/NikitHamal/Sakhiya): the three Nepali voices and the English voice Sakhiya, by Nikit Hamal, Sakhiya Preview Model License 2.0: not for
  commercial use, not for training other voices, not for imitating real people. The author's model files are downloaded unchanged; two small parts without trained weights
  (`scripts/make_sakhiya_sound.py`) join them. The licence is downloaded with the voices.
* Mili (Chinese, by kevinzhow) speaks with the voice of Tsukuyomi-chan (Rei Yumesaki, https://tyc.rei-yumesaki.net/): free character material under the Tsukuyomi-chan Corpus Terms. Its speech
  must not be used to attack or criticize people, to support or oppose politics, religions or ideologies, for strong content without an age restriction, or as voice material for others.
* Jahnavi (Malayalam, by AslamSDM) is CC BY-SA 4.0, trained on synthetic speech by Tamal Hansda (CC BY-SA 4.0) from a voice of Maya Research.
* Suqing, Linxi and Luchuan (Chinese, by kevinzhow, https://huggingface.co/kevinzhow/mili-tts), synthetic voices, are Apache-2.0, and so is tiny-voca-pico (English, by Sebastian Bodza, https://huggingface.co/SebastianBodza/tiny-voca-pico).
* The two voices of Taiwan (Chinese, luroufan-tts by Jakevin, https://huggingface.co/Jakevin/luroufan-tts) are Apache-2.0; the recordings are from Common Voice 25, CC0-1.0.
* The English male narrator was made by Smit TV with Tiny Voca Voice Creator from speech of VoxCPM2; it is free, for non-commercial use only.
* K2-3481 (English, Chinese and Japanese, by uezo), Mirai (Uchinoko LIFE) and Shiori (libratechw), designed voices of no real person, are Apache-2.0.
* Indonesian (tiny-voca-id by kudaliar and contributors, https://github.com/0xNoramiya/tiny-voca-id), four synthetic voices, is Apache-2.0.
* Polish: MikołAI is OpenMDW-1.1; the first słyszę głosy is CC BY-NC 4.0, not for commercial use; its version 2 is Apache-2.0.
* The authors of the Uzbek, Greek, Urdu, Hindi, Telugu and MikołAI voices, of the second Persian voice and of the Indian languages model
  publish PyTorch weights; the ONNX copies are on this project's `voices` branch, with the samples of all voices.
* The ONNX copy of Erdapfel, its two models joined into one, is there too, and those of the Argentinian Spanish voices (alpa-es) and four Chinese
  models (by songLucasXXX, xiaoliukuailiu, Eddylin03 and Allen Reder), all Apache-2.0. The Argentinian voices learned from OpenSLR 61 by Google (CC BY-SA 4.0).
* Belarusian: the seven voices of SmallBE are MIT; the two of SmallBE Advanced are CC BY-NC 4.0, not for commercial use. Their dictionaries are LGPL-3.0.
* The Japanese voices yamato, mio (chibi-tts by Simulacra), torano (tlano), mimi (imaminet), menene (gincho19), shitora (pipolll), professor-c (tecra-H) and ailog (AILogDev) are Apache-2.0, and so is chibi-yomi,
  which reads their text. Their ONNX copies are on the `voices` branch.
* The Japanese voices lowyoung, kai, shi, masaki, sae, suzu, fuuka and sin are Apache-2.0: 音声モデル: うちのこLIFE公式ボイス (Uchinoko LIFE Voice Models), https://github.com/uchinoko70/voice-park,
  chibi-tts (Apache-2.0): https://github.com/simulacra-inc/chibi-tts. They are designed voices of no real person, not for imitating anyone or deceiving people. The Japanese voices oneesan and
  sasayaki (sorafjah) and the Chinese voices of chibi-cn-tts (SwufeFox) and chibi-zh (vorojar) are Apache-2.0 too. All their ONNX copies are on the `voices` branch.
* The Japanese voices JVNV F1, F2, M1 and M2 (Mean-Style Tiny-VOCA by WariHima) are CC BY-SA 4.0. They learned from the emotional recordings of the JVNV corpus (Detai Xin,
  Junfeng Jiang, Shinnosuke Takamichi, Yuki Saito, Akiko Aizawa and Hiroshi Saruwatari, CC BY-SA 4.0). The changed ONNX copies on the `voices` branch have the same licence.
* Little TTS (English, TuringLogic / ub1979), two voices, is CC BY-NC 4.0, not for commercial use. It learned from Hi-Fi TTS (CC BY 4.0).
* small_tts (Factory Group, Belgrade), 88 voices in Serbian, English, French, Chinese, German, Spanish, Russian and Arabic: Copyright (c) 2026 Factory Group, Belgrade, Serbia
  (https://github.com/andrijaster/small_tts). Free for research and other non-commercial use; commercial use needs the written agreement of Factory Group. The ONNX copy on the
  `voices` branch is under the same terms, and its licence is downloaded with the voices. Recordings: FLEURS-R, SIWIS, ClArTTS and a Serbian set of one speaker (CC BY 4.0), LJ Speech
  (public domain) and Thorsten-Voice (CC0). The Serbian accents (package `sr-accents`) are CC BY-SA 4.0, by the same group from srLex 1.3 (Nikola Ljubešić) and Wiktionary.
* The 59 Japanese voices of ことせかい 音声カタログ (limura, https://github.com/limura/NovelSpeaker-VoiceCatalog) are Apache-2.0, made with chibi-tts. They are synthetic voices of no real
  person, not for imitating anyone.
* The Japanese voice [female-professor-c](https://huggingface.co/tecra-H/chibi-tts-female-professor-c) is CC BY 4.0, by tecra-H, who agreed to its use here. It is based on chibi-tts by Simulacra (Apache-2.0).
* Uzbek: Lumo (repli-ai) is Apache-2.0, Gapiring Nano (islomov) CC BY 4.0. English: Parlando 5M (DanielSuncost; here in its neutral style only) and esp32s3-tts (RustyDrops) are Apache-2.0.
* aula-voice (Lucas Ávila), four voices: British English Emma and George, Latin American Spanish and Brazilian Portuguese Dora, are Apache-2.0. Three of them learned
  from Kokoro-82M (Apache-2.0), George from Ming-3.0-tts (MIT, inclusionAI).
* MX1 (tiny-speech by larsboesen-prog), a designed voice that speaks Mexican Spanish and English, is Apache-2.0. hadith-tts (famashines), two voices for Classical Arabic, is Apache-2.0;
  the first learned from ClArTTS (MBZUAI, CC BY 4.0), recordings of LibriVox read by Youssef Safiljil, the second is a designed voice.
* The German and English Fraunhofer voices (tiny-voca-de-en by Fraunhofer IEM) are Apache-2.0. They are designed voices of no real person, and their authors do
  not allow using them to imitate anyone or to deceive people. The German ones are read by the German MFA dictionary (Michael McAuliffe, Morgan Sonderegger, CC BY 4.0)
  as changed by Phony (byteowlz, MIT), and by the reading model of the apptor voices.
* Danish (tiny-voca-da) is Apache-2.0. Its pronunciations come from the NST dictionary (Nordisk Språkteknologi, Språkbanken, CC0) and a reading model made with
  DeepPhonemizer (MIT); both are the package `da-g2p` on the `voices` branch.
* Bulgarian (Глас БГ by monydochev) is CC BY 4.0, made from Kartoffel-TinyVoca; its stress model and word lists are MIT. Finnish (tiny-voca-fi by Zokker1) is
  Apache-2.0, and its sound is made by Vocos (MIT).
* Jata Talk Mini (Arabic) is CC BY-NC 4.0, and the Urdu voice by zafar205, itself Apache-2.0, learned from CC BY-NC 4.0 recordings: not for commercial use.
* The very small Bengali, Gujarati, Hindi and Malayalam voices by Tamal Hansda are Apache-2.0 (1 million parameters each, so they sound rough). The Bengali word list is by Google, CC BY 4.0.
* The ONNX copies of these, of the larger Hindi model by RL10x and of Kartoffel Small are on the `voices` branch, each with its source and licence.
* Apache-2.0 too: Shobdo (Bengali, Muhib Karim), tiny-voca-mix (Chinese with English, huyyxy), tiny-voca-es-419 (Emmanuel Riveros), awaaz-lite (English, from the public
  domain LJ Speech recordings) and the very small English voice by Tamal Hansda. The Arabic voice Halabi (BenkadourKhaled) is made from the Arabic Speech Corpus by Nawar Halabi, CC BY 4.0.
* The Latin American voices æ-F1 and æ-M1 (tiny-voca-latam, Yael Méndez) are GPL-3.0, the model they belong to (Marcos Maceo) Apache-2.0.
* Елена Соболева (Russian) is GPL-3.0. It is made from the recordings of the RHVoice voice created by Никита Харламов (Nikita Kharlamov), with his permission, and based on
  tiny-voca-ru by egnch (Apache-2.0). The model is on the `voices` branch with its licence.
* voca-ru (Russian, SuhEugene) is Apache-2.0, released by its author for personal and research use.
* Tiny Vanya (Russian) is Dialogs OpenRAIL, which has use restrictions.
* The HD voices Jessica and Adam are Apache-2.0 (trained on speech made with Kokoro-82M), Raya and Iseke CC BY 4.0 (KazakhTTS by ISSAI).
* Emma and Phoebe have no license granted and are for personal use only: they were fine-tuned on synthetic speech from
  Microsoft's voices (not affiliated with Microsoft). They are in [tinyvoca-extra-voices](https://github.com/Smit-TV/tinyvoca-extra-voices).

**Pronunciation dictionaries** (in [TinyVocaResources](https://github.com/Smit-TV/TinyVocaResources), attribution in its `dictionaries/NOTICE.txt`)

| Dictionary | License |
|---|---|
| English: Montreal Forced Aligner US ARPA dictionary | CC BY 4.0 |
| English: Britfone | MIT |
| Russian: RUAccent | MIT |
| Russian: Wiktionary (via kaikki.org) | CC BY-SA 4.0 |
| Russian: OpenRussian | CC BY-SA 4.0 |
| 23 other languages: English words, English names and brands (made from the CMU Pronouncing Dictionary and wordfreq) | CC BY-SA 4.0 |
| 17 languages: words of the language itself (made from Wiktionary, Montreal Forced Aligner, VoxCommunis, ipa-dict and Google's lexicons) | CC BY-SA 4.0 |
| Chinese: words with characters of several readings (made from phrase-pinyin-data and ipa-dict) | CC BY 3.0 |

## Credits

The voice models are the work of the tiny-voca project by Muhammed Nazeem and of the community model
authors listed in `catalog.json` and `SOURCES.md`.
