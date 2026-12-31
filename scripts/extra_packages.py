"""Voice packages the APK offers beyond the Linda add-on's catalog. Each was checked: its ONNX graph
takes the standard tiny-voca inputs and its text front end is in python/tvf/frontends (read for
network access, programs run and eval/exec before it was added). rev: pinned by hf_packages.py."""

STYLES = lambda prefix, lang_name: [  # noqa: E731  (the 8 styles of oddadmix's multi-voice models)
    [f"{prefix}-a000", f"{lang_name} Assistant (female)", "female", 0], [f"{prefix}-am6", f"{lang_name} Assistant (male)", "male", 1],
    [f"{prefix}-nf2", f"{lang_name} News (female)", "female", 2], [f"{prefix}-nm2", f"{lang_name} News (male)", "male", 3],
    [f"{prefix}-sf1", f"{lang_name} Story (female)", "female", 4], [f"{prefix}-sm3", f"{lang_name} Story (male)", "male", 5],
    [f"{prefix}-pf4", f"{lang_name} Promo (female)", "female", 6], [f"{prefix}-pm2", f"{lang_name} Promo (male)", "male", 7]]

GH, RAW = "https://github.com/", "https://raw.githubusercontent.com/"  # files outside Hugging Face, by their whole address
# This project's "voices" branch: converted models and samples. A voice keeps the commit it was published with (a new
# rev makes the app download it again); SAMPLES_COMMIT is the newest one, with the samples of all voices.
CONVERTED, KAZAKH = "376ecb1f2274d9667c1acbd3b433e8fc8ed610ab", "b3dd6dd2f34221943cfa57710aa3ae01aa867a72"
HD = "3177c15bbe50e329a3520f9e40bb7c0299edc080"
NEW = "7836691403e5d98ce7d1832122926ca0beebd7e7"  # Bengali, Sanskrit, Malayalam and Belarusian: their samples and the Belarusian dictionaries
ASIA = "3fd6653f845bcb3dc2184224d4fbc6c5d1e14614"  # Persian, Uzbek and the Indian languages, and the samples of all voices
CHINESE = "e47505030ef7628f6f499e4855175f3e279f2002"  # Chinese and Argentinian Spanish
DANISH = "bf1775ddeaedfebe72dca3b76fcb6a933caa2d72"
JAPANESE = "e6486a64b5cd7a94c23c75809b4b87db7639867e"
FRAUNHOFER = "4476d3c435a91d2666610c39c51b219aa39fbe43"
EGYPTIAN = "842cdd9cb96311a6ddcc93eb8f4a49320e154f22"
SAMPLES_COMMIT = "2d9bcf2f6b768b05b25f1a8fedc15d003ba152fe"
FREE = "f9dc76b154ba21995c29373bab054f3cfe2a2bea"  # the voices of December 2026: Bulgarian, Finnish, more of the languages that were there
MORE = "aec6a62401ca7c3883dfc94a8aae34a14cf3f97f"
NEWEST = "713934bd6886e75a251a9b7b1d846003dde5304f"  # MX1, chibi-cn-tts and more Japanese voices
YUANQI = "dcbae72d8c7b5c1488fa3b4b251c2dc6e8ae4f82"  # apart, so that the others need no new download
JVNV = "bb7b1fbf82ddfac990ea3b1b04e13333d8c2c01f"  # Mean-Style Tiny-VOCA
MIDNIGHT = "d9b48896439f5edf13d41cc2f0e574bd3cf6a6f7"  # small_tts with Serbian, the catalogue of Kotosekai, more Uzbek and English voices: 25 December 2026
ELENA = "a0f3906a44ea8f41cc5c2d28b41de2963a01e618"  # Елена Соболева, Russian
OWN = "0045cceaa8a40752acbd4f81868f670b3a1da415"  # John, Anastasia, Денис, Настя and the Kurdish voices: trained by this project
SEVEN = "c06b0524fc7e42ce7603d4da1c31662b016e0aaf"  # fuuka and sin, chibi-zh
THAI = "0c8d62566ffdbf1c8124aba6d55b4e5c641e7193"  # Xajja TTS
RESOURCES = GH + "Smit-TV/TinyVocaResources/releases/download/voices-1/"  # where all voices are now (use_resources.py)
NOTICES = ("NOTICE.txt", "LICENSE-Apache-2.0.txt")
PENDING = "pending"  # converted, but not uploaded: hf_packages.py and make_catalog.py know this word
INDIC = RAW + f"Smit-TV/TinyVocaAndroid/{ASIA}/voices/indic-30m/"
VOCOS = "d249e253fab6c8b4e4496dfe634afdec7eda7be0"
# Emma and Phoebe are in a repository of their own, with their samples (at EXTRA_SAMPLES).
EXTRA_SAMPLES = "e2175e06bb8b175bdb50a6b713e2f92f68bab3c8"
EXTRA_REPO, EXTRA = "Smit-TV/tinyvoca-extra-voices", "342b62469d5146540d574fd5a761fbec2b0dd999"
RU_PHOEBE = "e2175e06bb8b175bdb50a6b713e2f92f68bab3c8"  # its model; the others keep the commit they were published with


def own(commit, voice, parts=False, repo="Smit-TV/TinyVocaAndroid"):
    base = RAW + f"{repo}/{commit}/voices/{voice}/"
    names = ["model.onnx", "decoder.onnx", "model.json"] if parts else ["model.onnx", "model.json"]  # parts: the HD voices
    return {base + n: n for n in names}


def licensed(commit, voice, *more):
    """own(), with the licence files beside the model."""
    base = RAW + f"Smit-TV/TinyVocaAndroid/{commit}/voices/{voice}/"
    return {**own(commit, voice), **{base + n: n for n in ("LICENSE.txt", "LICENSE-Apache-2.0.txt", *more)}}


FREE_NC = "Free license, for non-commercial use only. Source: VoxCPM2, trained by Smit TV (synthetic voices, not real people). "

# the voices of limura's catalogue, by the numbers they have here; its own names
KOTO = dict(item.split("=") for item in (
    "f01=ナレーター1|f02=上司1|f03=上司2|f04=上司3|f05=同僚1|f06=同僚2|f07=同僚3|f08=妖艶なお姉さん1|f09=妖艶なお姉さん2|f10=子供2|"
    "f11=子供3|f12=子供5|f13=子供4 はねっかえり|f14=子供1 柔らかい|f15=市民1|f16=市民2|f17=市民3|f18=市民4|f19=市民5|f20=市民6|"
    "f21=市民7|f22=市民8|f23=幼女1|f24=幼女2|f25=悪童1|f26=気が強い1|f27=気が強い2|f28=職人気質1|f29=職人気質2|f30=高齢1|f31=高齢2|"
    "m01=アナウンサー1|m02=ナレーター1|m03=上官1|m04=上官2|m05=上官3|m06=主人公系1|m07=二枚目1|m08=二枚目2|m09=兵士1|m10=兵士2|"
    "m11=兵士3|m12=兵士4|m13=初老1|m14=初老2|m15=商人1 すり寄ってくる感じ|m16=威勢が良い1|m17=嫌味な男1|m18=嫌味な男2|m19=子供3|"
    "m20=子供4|m21=子供2 幼い|m22=子供1 落ち着いてる|m23=学生1|m24=老人2|m25=老人3 長老|m26=老人1 高めの声|m27=腹黒系1|m28=腹黒系2").split("|"))
# small_tts: language -> (its name, locale, frontend, what else it needs, woman, man, [(voice, place in the model)]); voices recorded in the language
SMALL_LICENSE = ("small_tts model licence: not for commercial use (Copyright (c) 2026 Factory Group, Belgrade, Serbia, https://github.com/andrijaster/small_tts; "
                 "converted to ONNX, the same terms). Recordings: ")
SMALL = {
    "sr": ("Srpski", "sr-RS", "fork:sr", ["sr-accents"], "žena", "muškarac", "f1 f2 f3 f4 f5 f6 m1 m2 m3 m4 single-f", 0),
    "en": ("English", "en-US", "en", ["en-phonemizer"], "female", "male", "f1 f2 f3 f4 f5 f6 f7 f8 f9 f10 m1 m2 m3 m4 m5 m6 m7 m9 LJ-f", 11),
    "fr": ("Français", "fr-FR", "fork:fr_sm", [], "femme", "homme", "f1 f2 f3 f4 f5 m1 m2 m3 m4 SIWIS-f", 30),
    "zh": ("中文", "zh-CN", "fork:zh_sm", [], "女", "男", "f1 f2 m1 m2 m3 m4 m5", 40),
    "de": ("Deutsch", "de-DE", "fork:de_sm", ["de-words", "de-g2p"], "weiblich", "männlich", "f1 f2 f3 f4 m1 m2 m3 m4 Thorsten-m", 47),
    "es": ("Español", "es-ES", "fork:es_sm", [], "mujer", "hombre", "f1 f2 f3 f4 f5 f6 m1 m2 m3 m4", 56),
    "ru": ("Русский", "ru-RU", "ru", [], "женский", "мужской", "f1 f2 f3 f4 f5 f6 f7 m1 m2 m3 m4 m5 m6 m7", 66),
    "ar": ("العربية", "ar-001", "fork:ar_sm", ["ar-diacritizer"], "امرأة", "رجل", "ClArTTS-m f1 f2 f3 f4 f5 f6 f7", 80)}


CHAIN = ("lengths.onnx", "decoder.onnx", "vocoder.onnx", "NOTICE.txt", "LICENSE-MODELS.md", "LICENSE-TINY-VOCA.txt")
SAKHIYA = ("Voice by Sakhiya (Nikit Hamal, https://github.com/NikitHamal/Sakhiya), Sakhiya Preview Model License 2.0: not for commercial use, not for training other voices, "
           "not for imitating real people. Say that the speech is synthetic where it could be taken for a person's")


MILI2 = "30c8a1c4edf73c162a73a7a78aefc734019a85f3"  # their version 0.2.0
MILI = "5e3e9c79d4d21f04d1265e3c804919a327c05246"  # Suqing, Luchuan and Linxi


def resources(voice, *names, model=("model.onnx", "model.json")):
    """Files of a release of TinyVocaResources, where new voices go directly."""
    return {f"{RESOURCES}{voice}.{n}": n for n in (*model, *names)}


def small(language):
    own_name, locale, frontend, needs, woman, man, voices, first = SMALL[language]
    recordings = "FLEURS-R" + dict(sr=" and a set of one speaker", en=" and LJ Speech", fr=" and SIWIS", de=" and Thorsten-Voice", ar=" and ClArTTS").get(language, "")

    def title(voice):  # f3: "Srpski, small_tts F3, žena"
        name = voice[:-2] if voice[-2] == "-" else voice.upper()
        return ("，" if language == "zh" else "، " if language == "ar" else ", ").join((own_name, f"small_tts {name.replace('single', 'F7')}", woman if is_female(voice) else man))

    def is_female(voice):
        return (voice[-1] if voice[-2:-1] == "-" else voice[0]) == "f"
    return dict(repo="github.com/andrijaster/small_tts", rev=MIDNIGHT, requires=["small-tts", *needs], model="small-tts", language=language, locale=locale,
                **({"bilingual": True} if language == "sr" else {}),  # Serbian is written in both alphabets
                name=f"{own_name}: small_tts", license=SMALL_LICENSE + recordings + ", CC-BY-4.0", frontend=frontend,
                files={RAW + f"Smit-TV/TinyVocaAndroid/{MIDNIGHT}/voices/small-tts/{language}.json": "model.json"},
                voices=[[f"{language}-sm-{v}", title(v), "female" if is_female(v) else "male", first + i] for i, v in enumerate(voices.split())])


AULA, GEORGE = "github.com/lucasavila00/aula-voice", "c097d5f624c3ddc2235cc7ac93eaffce62ae744e"  # George: the commit with his model


def aula(release):
    """The author's own files, of a release."""
    base = f"{GH}lucasavila00/aula-voice/releases/download/{release}/"
    return {base + "model.onnx": "model.onnx", base + "config.json": "model.json"}


POCKET = "https://huggingface.co/datmt24/pocket-voices/resolve/b42bb3d1bd2a88185d1d06e3476966f345a56619/"

def feworker(voice):
    return {RAW + f"feworker/tiny-voca/4d65bcbac35bb3868f10dcb6adc6adfb3566cf21/weights/{voice}/{n}": n for n in ("model.onnx", "model.json")}

def extra(voice, language, name, speaker, trained_on, parts=False, commit=EXTRA):
    locale, base, more = ("en-US", "tiny-voca", {"requires": ["en-phonemizer"]}) if language == "en" else ("ru-RU", "tiny-voca-ru", {})
    return dict(repo="github.com/" + EXTRA_REPO, rev=commit, language=language, locale=locale, name=name, **more,
        license="No license granted. For personal use only, please don't redistribute. "
                f"Fine-tuned from {base} on synthetic speech from Microsoft's {trained_on} voice. Not affiliated with Microsoft.",
        frontend=language, files=own(commit, voice, parts, EXTRA_REPO), voices=[[voice, speaker, "female", 0]])


OWN_BE = RAW + f"Smit-TV/TinyVocaAndroid/{NEW}/voices/be-g2p/"
KARTOFFEL = ("f01 f02 f03 f04 f05 f06 f07 f11 f12 f13 f14 f15 f16 f18 f19 f20 f21 f24 f25 f26 f27 f28 f29 f30 f31 f32 m02 m03 m04 m06 m07 m08 m09 m10 m11 m12 m13 m14 m15 m16 m17 m20 m21 m22 m24 m25 m26 m27 m29 m30 m32 s01 s02 s03 s04 s05 s06 s07 s08 s09 s10 s11 s12 s13 s14 s15 s16 s17 s18 s19 s20 s21 s22 s23").split()
PACKAGES = {
    # Arabic: the CATT diacritizer (shared by every Arabic model), then the models.
    "ar-diacritizer": dict(repo="Messam174/tiny-voca-arabic-TTS-saudi", hidden=True, language="ar", locale="ar-001",
        name="Arabic diacritizer (CATT)", license="Apache-2.0 (abjadai/catt)",
        files={"code/catt_tashkeel/onnx_models/ed_model/encoder.onnx": "encoder.onnx",
               "code/catt_tashkeel/onnx_models/ed_model/decoder.onnx": "decoder.onnx",
               "code/catt_tashkeel/LICENSE": "LICENSE"}),
    "ar-tinyvoca": dict(repo="oddadmix/tiny-voca-arabic-v2.1", requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية: tiny-voca-arabic v2.1, 8 styles", license="Apache-2.0", frontend="fork:ar",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"}, voices=STYLES("ar", "Arabic")),
    "ar-micro": dict(repo="oddadmix/micro-voca-arabic", requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية: micro-voca-arabic, 8 styles (smaller model)", license="Apache-2.0", frontend="fork:ar",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"}, voices=STYLES("ar-micro", "Arabic Micro")),
    "ar-tinyvoca-v1": dict(repo="oddadmix/tiny-voca-arabic", requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية: tiny-voca-arabic v1 (a000)", license="Apache-2.0", frontend="fork:ar",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-v1-a000", "Arabic v1 (female)", "female", 0]]),
    "ar-msa": dict(repo="kadzaki/tiny-voca-msa", requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية: tiny-voca-msa (kadzaki)", license="Apache-2.0", frontend="fork:ar",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-msa-a000", "Arabic MSA, kadzaki (female)", "female", 0]]),
    "ar-saudi": dict(repo="Messam174/tiny-voca-arabic-TTS-saudi", requires=["ar-diacritizer"], language="ar", locale="ar-SA",
        name="العربية: Saudi male voice (Messam174)", license="Apache-2.0", frontend="fork:ar",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-saudi", "Arabic, Saudi (male)", "male", 0]]),
    # Arabic of a country with English words (and French ones) in it, by a generator that has no pitch input (Engine.runStandard)
    "ar-saudi-neural": dict(repo="oddadmix/tiny-voca-neural-saudi-code-switching", rev="e43cdcacff35b1bbd5a64b87d29523e10277d963",
        requires=["ar-diacritizer", "en-phonemizer"], language="ar", locale="ar-SA",
        name="العربية: Saudi with English, neural", license="Apache-2.0", frontend="fork:ar_sa",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-sa-F", "Arabic, Saudi with English (female)", "female", 1], ["ar-sa-M", "Arabic, Saudi with English (male)", "male", 0]]),
    "ar-saudi-switching": dict(repo="oddadmix/tiny-voca-saudi-code-switching", rev="19df6ee389dd68a922084120cceba32c51cfab29",
        requires=["ar-diacritizer", "en-phonemizer"], language="ar", locale="ar-SA",
        name="العربية: Saudi with English", license="Apache-2.0", frontend="fork:ar_sa",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-sc-F", "Arabic, Saudi with English 2 (female)", "female", 1], ["ar-sc-M", "Arabic, Saudi with English 2 (male)", "male", 0]]),
    # Egyptian: its phonemizer is a fork of eSpeak NG (libespeak-arz.so) with 41 MB of words, which come as arz-g2p
    "arz-g2p": dict(repo="oddadmix/tiny-voca-neural-egyptian-code-switching", rev=EGYPTIAN, hidden=True, language="ar", locale="ar-EG",
        name="Egyptian eSpeak NG voice and lexicon", license="GPL-3.0 (oddadmix's fork of eSpeak NG)",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{EGYPTIAN}/voices/arz-g2p/data.tar.xz": "data.tar.xz"}),
    "ar-egyptian-neural": dict(repo="oddadmix/tiny-voca-neural-egyptian-code-switching", rev="608ae27657690b44f18559a44f68b743e7c5604e",
        requires=["arz-g2p", "en-phonemizer"], language="ar", locale="ar-EG",
        name="العربية: Egyptian with English, neural", license="Apache-2.0", frontend="fork:arz",
        files={"tiny-voca-neural-egyptian-fp32.onnx": "model.onnx",
               RAW + f"Smit-TV/TinyVocaAndroid/{EGYPTIAN}/voices/ar-egyptian-neural/model.json": "model.json"},
        voices=[["ar-eg-F", "Arabic, Egyptian with English (female)", "female", 1], ["ar-eg-M", "Arabic, Egyptian with English (male)", "male", 0]]),
    "ar-levantine-neural": dict(repo="oddadmix/tiny-voca-neural-levantine-code-switching", rev="93f7e81a68d6e23e170ef2da92b5568778fd2e09",
        requires=["ar-diacritizer", "en-phonemizer"], language="ar", locale="ar-LB",
        name="العربية: Levantine with English and French, neural", license="Apache-2.0", frontend="fork:ar_lv",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-lv-F", "Arabic, Levantine (female)", "female", 1], ["ar-lv-M", "Arabic, Levantine (male)", "male", 0]]),
    # English, Spanish, Polish: with the front ends of other voices, or one of the same kind
    "en-fiato": dict(repo="cfahlgren1/fiato", rev="967de50b6a9ab673ef7de9f8f276fa93a8c0db81", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: fiato", license="Apache-2.0", frontend="en",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["en-fiato-F", "English Fiato (female)", "female", 0], ["en-fiato-M", "English Fiato (male)", "male", 1]]),
    "en-little": dict(repo="TuringLogic/little-tts", rev="550ce03fe781da74272d3103cfac5d282d819704", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Little TTS", license="CC BY-NC 4.0 (TuringLogic / ub1979); recordings: Hi-Fi TTS, CC BY 4.0. Not for commercial use.", frontend="en",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["en-little-92", "English Little TTS 92 (female)", "female", 0], ["en-little-6097", "English Little TTS 6097 (male)", "male", 1]]),
    "en-hd48": dict(repo="mlntcandy/tiny-voca-hd", rev="0b7e79e10095a7130b4fe7eff89f0df309604fce", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Tiny Voca HD (mlntcandy)", license="Apache-2.0", frontend="en", rate=48000,  # Engine makes 24 kHz of it
        files={"onnx/model.onnx": "model.onnx", "config.json": "model.json"},
        voices=[["en-hd48-F2", "English Tiny Voca HD (female)", "female", 0], ["en-hd48-M2", "English Tiny Voca HD (male)", "male", 1]]),
    "es-minivoz": dict(repo="github.com/ElMariones/mini-voz", rev="ad40085efb3fb13c905e4b4640855edf62471dd1", language="es", locale="es-ES",
        name="Español: mini-voz, 4 voces", license="Apache-2.0", frontend="fork:es_mv",
        files={RAW + "ElMariones/mini-voz/ad40085efb3fb13c905e4b4640855edf62471dd1/models/mini-voz.onnx": "model.onnx",
               RAW + "ElMariones/mini-voz/ad40085efb3fb13c905e4b4640855edf62471dd1/models/mini-voz.json": "model.json"},
        voices=[["es-mv-F1", "Español, mini-voz, mujer 1", "female", 0], ["es-mv-F2", "Español, mini-voz, mujer 2", "female", 1],
                ["es-mv-M1", "Español, mini-voz, hombre 1", "male", 2], ["es-mv-M2", "Español, mini-voz, hombre 2", "male", 3]]),
    "pl-glosy": dict(repo="Damaon/slyszeglosy", rev="23b63ff12db5f19260985031e64c2f45b89cc609", language="pl", locale="pl-PL",
        name="Polski: słyszę głosy", license="CC-BY-NC-4.0 (Damaon/slyszeglosy). Not for commercial use.", frontend="fork:pl",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["pl-glosy-F", "Polski, słyszę głosy, kobieta", "female", 0], ["pl-glosy-M", "Polski, słyszę głosy, mężczyzna", "male", 1]]),
    # Turkish, Portuguese and French: with front ends of their own
    "tr-clarvia": dict(repo="wite-tech/clarvia-tts-tiny", rev="1854ff474cf92199c1bf85c90a1402caca95b13f", language="tr", locale="tr-TR",
        name="Türkçe: Clarvia, 10 ses", license="Apache-2.0", frontend="fork:tr_cl",
        files={"onnx/model.onnx": "model.onnx", "config.json": "model.json"},
        voices=[*([f"tr-cl-F{i + 1}", f"Türkçe, Clarvia, kadın {i + 1}", "female", n] for i, n in enumerate((2, 3, 4, 5, 6))),
                *([f"tr-cl-M{i + 1}", f"Türkçe, Clarvia, erkek {i + 1}", "male", n] for i, n in enumerate((0, 1, 7, 8, 9)))]),
    "pt-broca": dict(repo="brenorb/tiny-broca", rev="3c221bd859f8307535f7ef3c923c76d10d35c5ba", language="pt", locale="pt-BR",
        name="Português (Brasil): tiny-broca", license="Apache-2.0", frontend="fork:pt_bc",
        files={"onnx/model.onnx": "model.onnx", "config.json": "model.json"},
        voices=[["pt-bc-F", "Português do Brasil, tiny-broca, feminina", "female", 0], ["pt-bc-M", "Português do Brasil, tiny-broca, masculina", "male", 1]]),
    "pt-semfence": dict(repo="semfence/tiny-voca-ptbr", rev="f231cbe318c9f972e27fd8dad5d8ebcfb40a672f", language="pt", locale="pt-BR",
        name="Português (Brasil): SemFence", license="CC-BY-4.0 (SemFence, Gustavo Toledo); pronunciation dictionary: MFA, CC-BY-4.0", frontend="fork:pt_sf",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["pt-sf-F", "Português do Brasil, SemFence, feminina", "female", 0], ["pt-sf-M", "Português do Brasil, SemFence, masculina", "male", 1]]),
    "fr-ymelka": dict(repo="ymelka/tiny-voca-french", rev="cb6769a5aca83a76a1a620aa0691aba74a0bd80d", language="fr", locale="fr-FR",
        name="Français: tiny-voca-french, 5 voix", license="Apache-2.0; voice SW: SIWIS corpus (Honnet, Lazaridis, Garner, Yamagishi), CC-BY-4.0", frontend="fork:fr_ym",
        files={"onnx/model.onnx": "model.onnx", "config.json": "model.json"},
        voices=[["fr-ym-F1", "Français, ymelka, femme 1", "female", 0], ["fr-ym-F2", "Français, ymelka, femme 2", "female", 2],
                ["fr-ym-SW", "Français, ymelka, femme 3 (SIWIS)", "female", 4], ["fr-ym-M1", "Français, ymelka, homme 1", "male", 1],
                ["fr-ym-M2", "Français, ymelka, homme 2", "male", 3]]),
    # Russian: another tiny-voca-ru model (same front end as egnch/tiny-voca-ru)
    "ru-vlapky": dict(repo="vlapky/tiny-voca-ru", language="ru", locale="ru-RU",
        name="Русский: tiny-voca-ru, vlapky (F, M)", license="Apache-2.0 (ruaccent stress data: MIT)", frontend="ru",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ru-vlapkyF", "Русский, vlapky, женский (F)", "female", 0], ["ru-vlapkyM", "Русский, vlapky, мужской (M)", "male", 1]]),
    # Portuguese
    "pt-br": dict(repo="Haple/tiny-voca-ptbr-kokoro", rev="596401fc87f1635f73326872001e370d3aedab9b", language="pt", locale="pt-BR",
        name="Português (Brasil): tiny-voca-ptbr-kokoro", license="Apache-2.0", frontend="fork:pt_br",
        files={"model/tiny-voca-ptbr.onnx": "model.onnx", "model/tiny-voca-ptbr.json": "model.json"},
        voices=[["pt-br-F", "Português do Brasil, feminina (F)", "female", 0], ["pt-br-M", "Português do Brasil, masculina (M)", "male", 1]]),
    "pt-pt": dict(repo="joserui/tiny-voca-pt-pt", rev="faba20309ed835125782d9fd72f70de0c0da9a63", language="pt", locale="pt-PT",
        name="Português (Portugal): tiny-voca-pt-pt 2.1", license="Apache-2.0 (pronunciation tables: MPL-1.1)", frontend="fork:pt_pt",
        files={"onnx/tiny-voca-pt-pt-2.1.onnx": "model.onnx", "onnx/tiny-voca-pt-pt-2.1.json": "model.json"},
        voices=[["pt-pt-F07", "Português europeu, feminina (F07)", "female", 0], ["pt-pt-M02", "Português europeu, masculina (M02)", "male", 1]]),
    # German, Italian, Gujarati, Hebrew, Chinese: published on GitHub
    "de-tinyvoca": dict(repo="github.com/marselnenaj/tiny-voca-de", rev="v0.2.0", language="de", locale="de-DE",
        name="Deutsch: tiny-voca-de", license="Apache-2.0", frontend="fork:de",
        files={GH + "marselnenaj/tiny-voca-de/releases/download/v0.2.0/tiny-voca-de.onnx": "model.onnx",
               GH + "marselnenaj/tiny-voca-de/releases/download/v0.2.0/tiny-voca-de.json": "model.json"},
        voices=[["de-F", "Deutsch, weiblich (DE-F)", "female", 0], ["de-M", "Deutsch, männlich (DE-M)", "male", 1]]),
    "de-kartoffel-neural": dict(repo="SebastianBodza/Kartoffel-TinyVoca-Nano", rev="fe5ae11e83c24ca3f5fd30f23a6337f861838108", language="de", locale="de-DE",
        name="Deutsch: Kartoffel, 74 Stimmen", license="CC-BY-4.0 (Sebastian Bodza)", frontend="fork:de_kf",
        files={"onnx/acoustic.onnx": "model.onnx", "onnx/vocoder.onnx": "vocoder.onnx",
               "src/dizione/built/lexicon.tsv": "lexicon.tsv", "src/dizione/built/g2p.npz": "g2p.npz"},
        voices=[[f"de-kf-{v}", f"Deutsch, Kartoffel, {dict(f='weiblich', m='männlich', s='Studio')[v[0]]} {v}", dict(f="female", m="male", s="unknown")[v[0]], i]
                for i, v in enumerate(KARTOFFEL)]),
    "it-vocina": dict(repo="github.com/OfficinePixel/vocina", rev="v1.0", language="it", locale="it-IT",
        name="Italiano: vocina", license="Apache-2.0", frontend="fork:it",
        files={GH + "OfficinePixel/vocina/releases/download/v1.0/vocina.onnx": "model.onnx",
               GH + "OfficinePixel/vocina/releases/download/v1.0/vocina.json": "model.json"},
        voices=[["it-I1", "Italiano, I1", "female", 0], ["it-I2", "Italiano, I2", "male", 1]]),
    "gu-voca": dict(repo="github.com/YashDayani/gujarati-tts", rev="9d191b27f5eaf5725567ababcee67a32e55ed882", language="gu", locale="gu-IN",
        name="ગુજરાતી: gujarati-voca, 3 styles", license="CC-BY-SA-4.0", frontend="fork:gu",
        files={RAW + "YashDayani/gujarati-tts/9d191b27f5eaf5725567ababcee67a32e55ed882/models/gujarati-voca.onnx": "model.onnx",
               RAW + "YashDayani/gujarati-tts/9d191b27f5eaf5725567ababcee67a32e55ed882/models/gujarati-voca.json": "model.json"},
        voices=[["gu-neutral", "ગુજરાતી, neutral", "unknown", 0], ["gu-happy", "ગુજરાતી, happy", "unknown", 1], ["gu-serious", "ગુજરાતી, serious", "unknown", 2]]),
    "he-g2p": dict(repo="renikud/renikud", rev="a59c632c8cbac0f8c63f298cad77ef3a3a2547c9", hidden=True, language="he", locale="he-IL",
        name="Hebrew reading model (renikud)", license="CC-BY-4.0 (renikud)", files={"model.onnx": "model.onnx"}),
    "he-tinyvoca": dict(repo="github.com/buzagloidan/tiny-voca-he", rev="fdc9b3080984c94768239989391fbaddcf9b5519", requires=["he-g2p"],
        language="he", locale="he-IL", name="עברית: tiny-voca-he", license="Apache-2.0 (reading model: CC-BY-4.0, renikud)", frontend="fork:he",
        files={RAW + "buzagloidan/tiny-voca-he/fdc9b3080984c94768239989391fbaddcf9b5519/models/he-v3/tiny-voca-he.onnx": "model.onnx",
               RAW + "buzagloidan/tiny-voca-he/fdc9b3080984c94768239989391fbaddcf9b5519/models/he-v3/tiny-voca-he.json": "model.json"},
        voices=[["he-AH", "עברית (AH)", "male", 0]]),
    "zh-qora": dict(repo="github.com/ValueMoonLab/qora-voca-zh", rev="3e17dceb552f00c7cd7c5bcd4b9ff748466ceafa", language="zh", locale="zh-CN",
        name="中文: qora-voca-zh", license="Apache-2.0", frontend="fork:zh",
        files={RAW + "ValueMoonLab/qora-voca-zh/3e17dceb552f00c7cd7c5bcd4b9ff748466ceafa/release/onnx/model.onnx": "model.onnx",
               RAW + "ValueMoonLab/qora-voca-zh/3e17dceb552f00c7cd7c5bcd4b9ff748466ceafa/release/onnx/model.json": "model.json"},
        voices=[["zh-F2", "中文，女声 (F2)", "female", 0], ["zh-M2", "中文，男声 (M2)", "male", 1], ["zh-M3", "中文，男声 (M3)", "male", 2]]),
    "mg-voca": dict(repo="darioooooo0o/malagasy-tts-mgvoca", rev="9474e447c0a9b63b44fea19e833f2999038738bf", language="mg", locale="mg-MG",
        name="Malagasy: mgvoca", license="Apache-2.0", frontend="fork:mg",
        files={"onnx/mgvoca.onnx": "model.onnx", "onnx/mgvoca.json": "model.json"},
        voices=[["mg-F", "Malagasy, vehivavy (F)", "female", 0], ["mg-M", "Malagasy, lehilahy (M)", "male", 1]]),
    "sw-tinyvoca": dict(repo="adoamesh/tiny-voca-swahili", rev="e1b97760bc6897b2dd6aae4cacd350197bc0ee85", language="sw", locale="sw-KE",
        name="Kiswahili: tiny-voca-swahili, 7 voices", license="CC-BY-SA-4.0", frontend="fork:sw",
        files={"swahili.onnx": "model.onnx", "metadata.json": "model.json"},
        voices=[[f"sw-{n}", f"Kiswahili, {n}", "male" if i == 3 else "female", i] for i, n in enumerate((1, 2, 3, 4, 5, 6, 8))]),
    # Persian: the reading model (Tiny Ava's own, from its Android app), then the voices
    "fa-g2p": dict(repo="github.com/mallahyari/tiny-ava", rev="188fd27c7df8a3672f06ccc172885916256b87e6", hidden=True, language="fa", locale="fa-IR",
        name="Persian reading model (Tiny Ava)", license="MIT",
        files={RAW + "mallahyari/tiny-ava/188fd27c7df8a3672f06ccc172885916256b87e6/android-app/app/src/main/assets/models/g2p_encoder.onnx": "g2p_encoder.onnx",
               RAW + "mallahyari/tiny-ava/188fd27c7df8a3672f06ccc172885916256b87e6/android-app/app/src/main/assets/models/g2p_decoder.onnx": "g2p_decoder.onnx"}),
    "fa-ava": dict(repo="mehdi-hf/tiny-ava", rev="3640815e1b1b428421b48f4a4b760e678f27dd39", requires=["fa-g2p"], language="fa", locale="fa-IR",
        name="فارسی: Tiny Ava v2", license="CC-BY-4.0. Powered by tiny-ava (Mehdi Allahyari / OncillaAI)", frontend="fork:fa",
        files={"onnx/tiny-ava-v2.onnx": "model.onnx", "onnx/tiny-ava-v2.json": "model.json"},
        voices=[["fa-parisa", "فارسی، پریسا", "female", 0], ["fa-mana", "فارسی، مانا", "female", 2]]),
    # Vietnamese, Korean, Japanese: one project, with inputs of its own (Engine.runTonal)
    "vi-pocket": dict(repo="datmt24/pocket-voices", rev="b42bb3d1bd2a88185d1d06e3476966f345a56619", language="vi", locale="vi-VN",
        name="Tiếng Việt: tiny-voca-vi 0.2.4", license="Apache-2.0", frontend="fork:vi",
        files={"onnx/vi/tiny-voca-vi-v0.2.4-hnvocos-fp16.onnx": "model.onnx"},
        voices=[["vi-male", "Tiếng Việt, nam", "male", 0], ["vi-female", "Tiếng Việt, nữ", "female", 1]]),
    "ko-pocket": dict(repo="datmt24/pocket-voices", rev="b42bb3d1bd2a88185d1d06e3476966f345a56619", language="ko", locale="ko-KR",
        name="한국어: pocket-voices", license="Apache-2.0", frontend="fork:ko", files={"onnx/ko/model_fp16.onnx": "model.onnx"},
        voices=[["ko-female", "한국어, 여성 (female-2)", "female", 1], ["ko-male", "한국어, 남성 (male-3)", "male", 0]]),
    "ja-pocket": dict(repo="datmt24/pocket-voices", rev="b42bb3d1bd2a88185d1d06e3476966f345a56619", language="ja", locale="ja-JP",
        name="日本語: pocket-voices", license="Apache-2.0", frontend="fork:ja", gain=2.0, files={"onnx/ja/model_fp16.onnx": "model.onnx"},
        voices=[["ja-female", "日本語、女性 (female-3)", "female", 1], ["ja-male", "日本語、男性 (male-6)", "male", 0]]),
    # Published by their authors as PyTorch weights only: converted to ONNX, unchanged otherwise, on the "voices" branch
    "uz-tinyvoca": dict(repo="Inomjonov/tiny-voca-uzbek-navoiy", rev=CONVERTED, language="uz", locale="uz-UZ",
        name="Oʻzbekcha: tiny-voca-uzbek-navoiy", license="Apache-2.0", frontend="fork:uz",
        files=own(CONVERTED, "uz-tinyvoca"),
        voices=[["uz-M2", "Oʻzbekcha, erkak", "male", 0]]),
    # German by apptor: words are read by a small model of its own, not by eSpeak NG
    "de-g2p": dict(repo="apptor/apptor-tiny-tts-at", rev="3571b07da6ca045b3ab79222fedadfc5c7c03845", hidden=True, language="de", locale="de-DE",
        name="German reading model (apptor-g2p-de)", license="Apache-2.0 (apptor)", files={n: n for n in ("apptor-g2p-de.onnx", "apptor-g2p-de.json")}),
    "de-apptor": dict(repo="apptor/apptor-tiny-tts", rev="0b6962273a1d6618f250cdbd621b56ba04b62cef", requires=["de-g2p"], language="de", locale="de-DE",
        name="Deutsch: apptor-tiny-tts", license="Apache-2.0 (apptor)", frontend="fork:de_ap",
        files={"apptor-tiny-tts-de.onnx": "model.onnx", "apptor-tiny-tts-de.json": "model.json"},
        voices=[["de-ap-F2", "Deutsch, apptor, weiblich", "female", 0], ["de-ap-M2", "Deutsch, apptor, männlich", "male", 1]]),
    "de-apptor-at": dict(repo="apptor/apptor-tiny-tts-at", rev="3571b07da6ca045b3ab79222fedadfc5c7c03845", requires=["de-g2p"], language="de", locale="de-AT",
        name="Deutsch (Österreich): apptor-tiny-tts-at", license="Apache-2.0 (apptor)", frontend="fork:de_at",
        files={"apptor-tiny-tts-at.onnx": "model.onnx", "apptor-tiny-tts-at.json": "model.json"},
        voices=[["de-at-F2", "Österreichisches Deutsch, apptor, weiblich", "female", 0], ["de-at-M2", "Österreichisches Deutsch, apptor, männlich", "male", 1]]),
    # Kartoffel's voices with an Austrian accent: its model for the sounds converted by convert_erdapfel.py; the dictionary is Kartoffel's
    "de-erdapfel-neural": dict(repo="apptor/Erdapfel-TinyVoca", rev="61e7738f34df8b059fdc861a797b31710b841a26", requires=["de-kartoffel-neural"],
        language="de", locale="de-AT", name="Deutsch (Österreich): Erdapfel, 74 Stimmen", license="CC-BY-4.0 (apptor, Sebastian Bodza; converted to one ONNX model)",
        frontend="fork:de_er", files={RAW + "Smit-TV/TinyVocaAndroid/a9c2ea2974dfb3b26d3f4bfab88ddaed05de97f5/voices/de-erdapfel/model.onnx": "model.onnx", "web/models/kartoffel-vocoder.onnx": "vocoder.onnx"},
        voices=[[f"de-er-{v}", f"Österreichisches Deutsch, Erdapfel, {dict(f='weiblich', m='männlich', s='Studio')[v[0]]} {v}",
                 dict(f="female", m="male", s="unknown")[v[0]], i] for i, v in enumerate(KARTOFFEL)]),
    # 64 designed voices of one model, 32 German and 32 English. Its German readings are those of the dictionary de-words.
    "de-words": dict(repo="Fraunhofer-IEM/tiny-voca-de-en", rev=FRAUNHOFER, hidden=True, language="de", locale="de-DE",
        name="German dictionary (MFA, Phony)", license="CC-BY-4.0 (Michael McAuliffe, Morgan Sonderegger; changed by Phony, byteowlz)",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{FRAUNHOFER}/voices/de-words/words.tsv": "words.tsv"}),
    "fraunhofer": dict(repo="Fraunhofer-IEM/tiny-voca-de-en", rev=FRAUNHOFER, hidden=True, language="de", locale="de-DE", name="tiny-voca-de-en",
        license="Apache-2.0 (Fraunhofer IEM)", files={RAW + f"Smit-TV/TinyVocaAndroid/{FRAUNHOFER}/voices/fraunhofer/model.onnx": "model.onnx"}),
    "de-fraunhofer": dict(repo="Fraunhofer-IEM/tiny-voca-de-en", rev=FRAUNHOFER, requires=["fraunhofer", "de-words", "de-g2p"], model="fraunhofer", language="de", locale="de-DE",
        name="Deutsch: Fraunhofer IEM, 32 Stimmen", license="Apache-2.0 (Fraunhofer IEM; designed voices of no real person, not for imitating anyone)", frontend="fork:de_fr",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{FRAUNHOFER}/voices/fraunhofer/de.json": "model.json"},
        voices=[[f"de-fr-{s}{i:02}", f"Deutsch, Fraunhofer, {word} {i + 1}", sex, first + i]
                for s, word, sex, first in (("f", "weiblich", "female", 0), ("m", "männlich", "male", 16)) for i in range(16)]),
    "en-fraunhofer": dict(repo="Fraunhofer-IEM/tiny-voca-de-en", rev=FRAUNHOFER, requires=["fraunhofer", "en-phonemizer"], model="fraunhofer", language="en", locale="en-US",
        name="English: Fraunhofer IEM, 32 voices", license="Apache-2.0 (Fraunhofer IEM; designed voices of no real person, not for imitating anyone)", frontend="en",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{FRAUNHOFER}/voices/fraunhofer/en.json": "model.json"},
        voices=[[f"en-fr-{s}{i:02}", f"English Fraunhofer {i + 1} ({sex})", sex, first + i] for s, sex, first in (("f", "female", 32), ("m", "male", 48)) for i in range(16)]),
    "ar-abodacs": dict(repo="abdullah/tiny-voca-ar-v2", rev="9e734029b6f3c8e706c3869a1337cf23ae6189cb", requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية: tiny-voca-ar 0.2", license="Apache-2.0 (abodacs)", frontend="fork:ar_ab", files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-ab-7001", "العربية، 7001", "male", 0], ["ar-ab-7003", "العربية، 7003", "male", 1]]),
    "it-lorenzo-chiara": dict(repo="github.com/carbogninalberto/tiny-voca-it", rev="v0.3.0", language="it", locale="it-IT",
        name="Italiano: tiny-voca-it, Lorenzo e Chiara", license="Apache-2.0 (recordings of the first training: CML-TTS, CC BY 4.0)", frontend="fork:it_lc",
        files={GH + "carbogninalberto/tiny-voca-it/releases/download/v0.3.0/tiny-voca-it.onnx": "model.onnx", GH + "carbogninalberto/tiny-voca-it/releases/download/v0.3.0/tiny-voca-it.json": "model.json"},
        voices=[["it-lc-lorenzo", "Italiano, Lorenzo", "male", 12], ["it-lc-chiara", "Italiano, Chiara", "female", 13]]),
    # Japanese by chibi-tts, whose code continues tiny-voca's; chibi-yomi gives the readings and the accents
    "ja-yomi": dict(repo="simulacra-inc/chibi-yomi", rev=JAPANESE, hidden=True, language="ja", locale="ja-JP",
        name="Japanese reading model (chibi-yomi)", license="Apache-2.0 (Simulacra)",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{JAPANESE}/voices/ja-yomi/{n}": n for n in ("reading.onnx", "accent.onnx", "yomi.json", "words.tsv")}),
    "ja-gachimoto": dict(repo="gachimoto/tiny-voca-ja", rev="d80f3834c2be696f6419195d5286b4b6cf0dc25d", requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: tiny-voca-ja", license="Apache-2.0 (gachimoto)", frontend="fork:ja_ga",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ja-ga-F2", "日本語、tiny-voca-ja (女性)", "female", 0], ["ja-ga-M2", "日本語、tiny-voca-ja (男性)", "male", 1]]),
    "ja-chibi": dict(repo="simulacra-inc/chibi-tts", rev=JAPANESE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts", license="Apache-2.0 (Simulacra)", frontend="fork:ja_ch", files=own(JAPANESE, "ja-chibi"),
        voices=[["ja-ch-yamato", "日本語、yamato (男性)", "male", 0], ["ja-ch-mio", "日本語、mio (女性)", "female", 1]]),
    "ja-torano": dict(repo="tlano/chibi-tts-torano", rev=JAPANESE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts-torano", license="Apache-2.0 (tlano)", frontend="fork:ja_ch", files=own(JAPANESE, "ja-torano"),
        voices=[["ja-ch-torano", "日本語、torano", "female", 0]]),
    "ja-mimi": dict(repo="imaminet/chibi-tts-mimi", rev=JAPANESE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts-mimi", license="Apache-2.0 (imaminet)", frontend="fork:ja_ch", files=own(JAPANESE, "ja-mimi"),
        voices=[["ja-ch-mimi", "日本語、mimi", "female", 2]]),
    "ja-menene": dict(repo="gincho19/menene-chibi-tts", rev=JAPANESE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: menene-chibi-tts", license="Apache-2.0 (gincho19)", frontend="fork:ja_ch", files=own(JAPANESE, "ja-menene"),
        voices=[["ja-ch-menene", "日本語、menene", "female", 2]]),
    "da-g2p": dict(repo="gowombat/tiny-voca-da", rev=DANISH, hidden=True, language="da", locale="da-DK",
        name="Danish dictionary (NST) and reading model", license="CC0 (NST dictionary), Apache-2.0 (reading model)",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{DANISH}/voices/da-g2p/{n}": n for n in ("nst.tsv", "encoder.onnx", "decoder.onnx", "g2p.json", "symbols.json")}),
    "da-tinyvoca": dict(repo="gowombat/tiny-voca-da", rev="25da95097d92c6aa6e9b133ff67d99b86c53804c", requires=["da-g2p"], language="da", locale="da-DK",
        name="Dansk: tiny-voca-da", license="Apache-2.0 (gowombat; recordings: CoRal, CC0)", frontend="fork:da",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["da-DA1", "Dansk, DA1 (mand)", "male", 0]]),
    "es-alpa": dict(repo="FranciscoCarlosErra/alpa-es", rev=CHINESE, language="es", locale="es-AR",
        name="Español (Argentina): alpa-es", license="Apache-2.0 (recordings: OpenSLR 61 by Google, CC BY-SA 4.0)", frontend="fork:es_al", files=own(CHINESE, "es-alpa"),
        voices=[["es-al-F", "Español de Argentina, Alpa (femenino)", "female", 0], ["es-al-M", "Español de Argentina, Alpa (masculino)", "male", 1]]),
    "ar-code-switching": dict(repo="oddadmix/tiny-voca-arabic-code-switching", rev="3b44d63ef4e4c81ba412dbeb81afed1ea909e807", requires=["ar-diacritizer", "en-phonemizer"],
        language="ar", locale="ar-001", name="العربية مع الإنجليزية: tiny-voca", license="Apache-2.0 (oddadmix)", frontend="fork:ar_cs",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["ar-cs-M", "العربية مع الإنجليزية، رجل", "male", 0], ["ar-cs-F", "العربية مع الإنجليزية، امرأة", "female", 1]]),
    "zh-song": dict(repo="songLucasXXX/tiny-voca-zh", rev=CHINESE, language="zh", locale="zh-CN",
        name="中文：tiny-voca-zh（songLucas）", license="Apache-2.0 (songLucasXXX)", frontend="fork:zh_so", files=own(CHINESE, "zh-song"),
        voices=[["zh-so-F", "中文，Lucas（女）", "female", 0], ["zh-so-M", "中文，Lucas（男）", "male", 1]]),
    "zh-xiao": dict(repo="github.com/xiaoliukuailiu/tiny-voca-zh", rev=CHINESE, language="zh", locale="zh-CN",
        name="中文：tiny-voca-zh（xiaoliukuailiu）", license="Apache-2.0 (xiaoliukuailiu)", frontend="fork:zh_wa", files=own(CHINESE, "zh-xiao"),
        voices=[["zh-xi-F", "中文，小六（女）", "female", 0], ["zh-xi-M", "中文，小六（男）", "male", 1]]),
    "zh-warm": dict(repo="Eddylin03/tiny-voca-zh-warm", rev=CHINESE, language="zh", locale="zh-CN",
        name="中文：tiny-voca-zh-warm", license="Apache-2.0 (Eddylin03)", frontend="fork:zh_wa", files=own(CHINESE, "zh-warm"),
        voices=[["zh-warm-M", "中文，Warm（男）", "male", 1]]),
    "zh-allen": dict(repo="AllenReder/tiny-voca-chinese", rev=CHINESE, language="zh", locale="zh-CN",
        name="中文：tiny-voca-chinese", license="Apache-2.0 (Allen Reder)", frontend="fork:zh_al", files=own(CHINESE, "zh-allen"),
        voices=[["zh-al-F", "中文，Allen（女）", "female", 0]]),
    "tr-zerre": dict(repo="erkint/zerre-tts", rev="55753a04ae624998cba86f7c17625616e318124e", language="tr", locale="tr-TR",
        name="Türkçe: zerre-tts, 2 ses", license="Apache-2.0", frontend="fork:tr_ze",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["tr-ze-A", "Türkçe, Zerre, erkek A", "male", 0], ["tr-ze-B", "Türkçe, Zerre, erkek B", "male", 1]]),
    "uz-nano": dict(repo="repli-ai/nano-uzbek-tts", rev=ASIA, language="uz", locale="uz-UZ",
        name="Oʻzbekcha: nano-uzbek-tts, 4 ovoz", license="Apache-2.0 (Basyra Agent)", frontend="fork:uz_na", files=own(ASIA, "uz-nano"),
        voices=[["uz-na-nilufar", "Oʻzbekcha, Nilufar", "female", 1], ["uz-na-madina", "Oʻzbekcha, Madina", "female", 2],
                ["uz-na-jasur", "Oʻzbekcha, Jasur", "male", 0], ["uz-na-bekzod", "Oʻzbekcha, Bekzod", "male", 3]]),
    "fa-oddadmix": dict(repo="oddadmix/tiny-voca-persian", rev=ASIA, requires=["fa-g2p"], language="fa", locale="fa-IR",
        name="فارسی: tiny-voca-persian", license="Apache-2.0", frontend="fork:fa_od", files=own(ASIA, "fa-oddadmix"),
        voices=[["fa-od-F", "فارسی، زن", "female", 1], ["fa-od-M", "فارسی، مرد", "male", 0]]),
    # One model of 14 Indian languages; seven of them have no other voice here
    "indic-30m": dict(repo="RL10x/tiny-voca-indic-30m", rev=ASIA, hidden=True, language="hi", locale="hi-IN", name="tiny-voca-indic-30m",
        license="CC-BY-4.0 (RL10x; recordings: AI4Bharat Rasa)", files={INDIC + "model.onnx": "model.onnx"}),
    **{f"{language}-indic": dict(repo="RL10x/tiny-voca-indic-30m", rev=ASIA, requires=["indic-30m"], model="indic-30m", language=language, locale=f"{language}-IN",
        name=f"{own_name}: tiny-voca-indic-30m", license="CC-BY-4.0 (RL10x; recordings: AI4Bharat Rasa)", frontend=f"fork:{language}",
        files={INDIC + f"{language}.json": "model.json"}, voices=[[f"{language}-F", f"{own_name}, {woman}", "female", index]])
       for language, own_name, woman, index in (
           ("ta", "தமிழ்", "பெண்", 4),
           ("kn", "ಕನ್ನಡ", "ಮಹಿಳೆ", 5),
           ("mr", "मराठी", "स्त्री", 12),
           ("pa", "ਪੰਜਾਬੀ", "ਔਰਤ", 11),
           ("or", "ଓଡ଼ିଆ", "ମହିଳା", 3),
           ("sd", "सिन्धी", "औरत", 9),
           ("mni", "ꯃꯤꯇꯩꯂꯣꯟ", "ꯅꯨꯄꯤ", 10),)},
    # Sorani, trained by this project from the Persian Tiny Voca (Apache-2.0) and AsoSoft's public recordings
    "ckb-tinyvoca": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=OWN, language="ckb", locale="ckb-IQ",
        name="کوردیی ناوەندی (سۆرانی): AsoSoft",
        license="Free, for research and non-commercial use only, with credit to AsoSoft (recordings: AsoSoft TTS Speech Corpus). Trained by Smit TV from tiny-voca-persian (oddadmix, Apache-2.0)",
        frontend="fork:ckb", files=licensed(OWN, "ckb-tinyvoca"), voices=[["ckb-sab_sul", "کوردی، sab_sul (ژن)", "female", 0]]),
    # Badini, trained by this project from the Sorani voice; the names are those of the data set
    "ku-badini": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=OWN, language="ku", locale="ku-IQ",
        name="کوردی (بادینی): BadiniSpeechNLP",
        license="CC BY-NC-ND 4.0, not for commercial use (recordings: BadiniSpeechNLP/badini-asr-benchmark, Mohammadamini et al. 2026). Trained by Smit TV from tiny-voca-persian (oddadmix, Apache-2.0)",
        frontend="fork:ku", files=licensed(OWN, "ku-badini", "LICENSE-CC-BY-NC-ND-4.0.txt"),
        voices=[["ku-spk1_female", "بادینی، spk1_female (ژن)", "female", 0], ["ku-spk5_female", "بادینی، spk5_female (ژن)", "female", 1],
                ["ku-spk4_male", "بادینی، spk4_male (مێر)", "male", 2]]),
    "el-tinyvoca": dict(repo="ComputationalLinguisticsPlatform/tiny-voca-gr", rev=CONVERTED, language="el", locale="el-GR",
        name="Ελληνικά: tiny-voca-gr", license="CC-BY-4.0", frontend="fork:el",
        files=own(CONVERTED, "el-tinyvoca"),
        voices=[["el-F", "Ελληνικά, γυναίκα", "female", 1], ["el-M", "Ελληνικά, άνδρας", "male", 0]]),
    "pl-mikolai": dict(repo="cpral/MikolAI-Tyci-Tyci-4.53M-0.3-Polish-PL-TTS", rev=CONVERTED, language="pl", locale="pl-PL",
        name="Polski: MikołAI Tyci Tyci 0.3", license="OpenMDW-1.1", frontend="fork:pl",
        files=own(CONVERTED, "pl-mikolai"),
        voices=[["pl-poziomka", "Polski, poziomka", "male", 0]]),
    "ur-tinyvoca": dict(repo="oddadmix/tiny-voca-urdu", rev=CONVERTED, language="ur", locale="ur-PK",
        name="اردو: tiny-voca-urdu", license="Apache-2.0", frontend="fork:ur",
        files=own(CONVERTED, "ur-tinyvoca"),
        voices=[["ur-F", "اردو، خاتون", "female", 1], ["ur-M", "اردو، مرد", "male", 0]]),
    "hi-tinyvoca": dict(repo="RL10x/tiny-voca-hindi-5m", rev=CONVERTED, language="hi", locale="hi-IN",
        name="हिन्दी: tiny-voca-hindi-5m, 8 styles", license="CC-BY-4.0", frontend="fork:hi",
        files=own(CONVERTED, "hi-tinyvoca"),
        voices=[["hi-neutral", "हिन्दी, neutral", "female", 0], ["hi-conv", "हिन्दी, conv", "female", 1], ["hi-happy", "हिन्दी, happy", "female", 2], ["hi-sad", "हिन्दी, sad", "female", 3], ["hi-anger", "हिन्दी, anger", "female", 4], ["hi-fear", "हिन्दी, fear", "female", 5], ["hi-surprise", "हिन्दी, surprise", "female", 6], ["hi-disgust", "हिन्दी, disgust", "female", 7]]),
    "te-tinyvoca": dict(repo="JaiJaya/telugu-tiny-voca", rev=CONVERTED, language="te", locale="te-IN",
        name="తెలుగు: telugu-tiny-voca", license="Apache-2.0", frontend="fork:te",
        files=own(CONVERTED, "te-tinyvoca"),
        voices=[["te-F", "తెలుగు, స్త్రీ", "female", 0], ["te-M", "తెలుగు, పురుషుడు", "male", 1]]),
    # Kazakh: fine-tuned from tiny-voca-ru on ISSAI's KazakhTTS
    "kk-tinyvoca": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=KAZAKH, language="kk", locale="kk-KZ",
        name="Қазақша: tiny-voca-kk (F, M)", license="CC-BY-4.0 (recordings: ISSAI KazakhTTS)", frontend="kk", files=own(KAZAKH, "kk-tinyvoca"),
        gain=4.5,  # its speech is that much quieter than the other voices'
        voices=[["kk-F", "Қазақша, әйел", "female", 0], ["kk-M", "Қазақша, ер", "male", 1]]),
    "kk-hd": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=HD, language="kk", locale="kk-KZ",
        name="Қазақша HD: Raya, Iseke", license="CC-BY-4.0 (recordings: ISSAI KazakhTTS)", frontend="kk", files=own(HD, "kk-hd", parts=True),
        gain=4.5,  # as kk-tinyvoca
        voices=[["kk-rayaHD", "Raya HD (әйел)", "female", 0], ["kk-isekeHD", "Iseke HD (ер)", "male", 1]]),
    # Bengali, Sanskrit, Malayalam
    "bn-swara": dict(repo="Xeven7/tiny-swara", rev="9432a340c46249c8acae4ff4b062d46b9cbd1991", language="bn", locale="bn-BD",
        name="বাংলা: tiny-swara", license="Apache-2.0", frontend="fork:bn", gain=2.5,  # quieter than the other voices
        files={"onnx/tiny-swara.onnx": "model.onnx", "config.json": "model.json"},
        voices=[["bn-F", "বাংলা, নারী", "female", 0], ["bn-M", "বাংলা, পুরুষ", "male", 1]]),
    "sa-alpa": dict(repo="77ethers/alpa", rev="10f84e71ab6bf40f00859e1fa763156a44541763", language="sa", locale="sa-IN",
        name="संस्कृतम्: alpa 0.2", license="Apache-2.0", frontend="fork:sa",
        files={"onnx/alpa-v0.2.onnx": "model.onnx", "onnx/alpa-v0.2.json": "model.json"},
        voices=[["sa-F", "संस्कृतम्, स्त्री", "female", 0], ["sa-M", "संस्कृतम्, पुरुषः", "male", 1]]),
    "ml-tui": dict(repo="Cyrax321/tui-voice-mini-ml", rev="9c2fee75373d81bbd62fbe2d683b1bad3c4415ea", language="ml", locale="ml-IN",
        name="മലയാളം: tui-voice-mini-ml", license="Apache-2.0", frontend="fork:ml", pitch=0.15,  # as its author sets it
        files={"onnx/tui-voice-mini-ml.onnx": "model.onnx", "config.json": "model.json"},
        voices=[["ml-F", "മലയാളം, സ്ത്രീ", "female", 0]]),
    # Belarusian: the dictionaries and the stress model (scripts/make_be.py), then the models of two licences
    "be-g2p": dict(repo="archivartaunik/SmallBE_TTS_Advanced", rev=NEW, hidden=True, language="be", locale="be-BY",
        name="Belarusian dictionaries (BelVoice, BelG2P)", license="LGPL-3.0 (BelVoice, BelG2P)",
        files={OWN_BE + "stress.tvd": "stress.tvd", OWN_BE + "grammar.tvd": "grammar.tvd",
               "https://huggingface.co/archivartaunik/SmallBE_TTS_Advanced/resolve/e65b048169db863f6814c28b06cbff73b7a9f3d8/models/stress-ml.onnx": "stress-ml.onnx"}),
    "be-tinyvoca": dict(repo="archivartaunik/SmallBE_TTS", rev="79ef96a5919f73a6c1d09a74e556c3291735167c", requires=["be-g2p"], language="be", locale="be-BY",
        name="Беларуская: SmallBE, 7 галасоў", license="MIT", frontend="fork:be", gain=1.5,
        files={"tiny-voca-be-multi7.onnx": "model.onnx", "tiny-voca-be-multi7.json": "model.json"},
        voices=[["be-zyhamont", "Беларуская, Зыгамонт", "male", 0], ["be-melez", "Беларуская, Мележ", "male", 1], ["be-belkorpus", "Беларуская, Белкорпус", "female", 2],
                ["be-voice4", "Беларуская, голас 4", "male", 3], ["be-voice3", "Беларуская, голас 3", "male", 4], ["be-voice5", "Беларуская, голас 5", "male", 5],
                ["be-knihi", "Беларуская, Кнігі", "male", 6]]),
    "be-advanced": dict(repo="archivartaunik/SmallBE_TTS_Advanced", rev="e65b048169db863f6814c28b06cbff73b7a9f3d8", requires=["be-g2p"], language="be", locale="be-BY",
        name="Беларуская: SmallBE Advanced", license="CC-BY-NC-4.0 (archivartaunik). Not for commercial use.", frontend="fork:be",
        files={"tiny-voca-be-vocoder.onnx": "model.onnx", "tiny-voca-be-vocoder.json": "model.json"},
        voices=[["be-female1", "Беларуская Advanced, жаночы", "female", 1], ["be-male1", "Беларуская Advanced, мужчынскі", "male", 0]]),
    # December 2026: every other Tiny Voca model whose licence lets it be passed on for free
    "en-heart": dict(repo="github.com/feworker/tiny-voca", rev="4d65bcbac35bb3868f10dcb6adc6adfb3566cf21", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Heart (feworker)", license="Apache-2.0", frontend="en", files=feworker("af_heart"),
        voices=[["en-heart", "English Heart (female)", "female", 0]]),
    "en-fenrir": dict(repo="github.com/feworker/tiny-voca", rev="4d65bcbac35bb3868f10dcb6adc6adfb3566cf21", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Fenrir (feworker)", license="Apache-2.0", frontend="en", files=feworker("am_fenrir"),
        voices=[["en-fenrir", "English Fenrir (male)", "male", 0]]),
    "en-pocket": dict(repo="datmt24/pocket-voices", rev=FREE, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: pocket-voices", license="Apache-2.0", frontend="en",
        files={POCKET + "onnx/en/model_fp16.onnx": "model.onnx", RAW + f"Smit-TV/TinyVocaAndroid/{FREE}/voices/en-pocket/model.json": "model.json"},
        voices=[["en-po-F", "English Pocket (female)", "female", 1], ["en-po-M", "English Pocket (male)", "male", 0]]),
    "pt-voco": dict(repo="elielsilva/voco-tts-ptbr-m1", rev="1ab24df884b38a912c79789566c57885134000d0", language="pt", locale="pt-BR",
        name="Português (Brasil): voco-tts M1", license="Apache-2.0", frontend="fork:pt_bc",
        files={"onnx/model.onnx": "model.onnx", "onnx/model.json": "model.json"},
        voices=[["pt-vo-M", "Português do Brasil, voco-tts, masculina", "male", 0]]),
    "vi-pocket3": dict(repo="datmt24/pocket-voices", rev="b42bb3d1bd2a88185d1d06e3476966f345a56619", language="vi", locale="vi-VN",
        name="Tiếng Việt: tiny-voca-vi 0.2.2, 3 giọng", license="Apache-2.0", frontend="fork:vi",
        files={"onnx/vi/tiny-voca-vi-v0.2.2-hnvocos-fp16.onnx": "model.onnx"},
        voices=[["vi-mai-anh", "Tiếng Việt, Mai Anh (nữ)", "female", 0], ["vi-quynh-anh", "Tiếng Việt, Quỳnh Anh (nữ)", "female", 1], ["vi-truc-ly", "Tiếng Việt, Trúc Ly (nữ)", "female", 2]]),
    "zh-pocket": dict(repo="datmt24/pocket-voices", rev="b42bb3d1bd2a88185d1d06e3476966f345a56619", language="zh", locale="zh-CN",
        name="中文：pocket-voices", license="Apache-2.0", frontend="fork:zh_po", files={"onnx/zh/model_fp16.onnx": "model.onnx"},
        voices=[["zh-po-F", "中文，Pocket（女）", "female", 1], ["zh-po-M", "中文，Pocket（男）", "male", 0]]),
    "zh-feixiao": dict(repo="github.com/feixiao/tiny-voca-zh", rev="2de1ff387bdc462abe7d0b244b7118c5ed32ec5b", language="zh", locale="zh-CN",
        name="中文：tiny-voca-zh（feixiao）", license="Apache-2.0", frontend="fork:zh_fx",
        files={RAW + "feixiao/tiny-voca-zh/2de1ff387bdc462abe7d0b244b7118c5ed32ec5b/weights/tiny-voca-zh.onnx": "model.onnx",
               RAW + "feixiao/tiny-voca-zh/2de1ff387bdc462abe7d0b244b7118c5ed32ec5b/weights/tiny-voca-zh.json": "model.json"},
        voices=[["zh-fx-F1", "中文，飞箫 F1（女）", "female", 0], ["zh-fx-M1", "中文，飞箫 M1（男）", "male", 1],
                ["zh-fx-F2", "中文，飞箫 F2（女）", "female", 2], ["zh-fx-F3", "中文，飞箫 F3（女）", "female", 4]]),  # M2 was not trained
    "nl-dennis": dict(repo="github.com/dennismaij/tiny-voca-multilingual", rev="b2137c6d37f53395dec2264a32cf5523c476f6ce", language="nl", locale="nl-NL",
        name="Nederlands: dennismaij", license="Apache-2.0", frontend="fork:nl_dm",
        files={RAW + "dennismaij/tiny-voca-multilingual/b2137c6d37f53395dec2264a32cf5523c476f6ce/exported/tiny_voca_nl.onnx": "model.onnx",
               RAW + "dennismaij/tiny-voca-multilingual/b2137c6d37f53395dec2264a32cf5523c476f6ce/exported/tiny_voca_nl.json": "model.json"},
        voices=[["nl-dm-F", "Nederlands, dennismaij, vrouw", "female", 0], ["nl-dm-M", "Nederlands, dennismaij, man", "male", 1]]),
    "ur-roman": dict(repo="zafar205/tiny-urdu-tts-4.5-million-parameters", rev="66b0afc03ff5ff8122f441a7d4e217c8165da0c2", language="ur", locale="ur-PK",
        name="اردو: tiny-urdu", license="Apache-2.0 (zafar205); its recordings are CC-BY-NC-4.0. Not for commercial use.", frontend="fork:ur_ro",
        files={"model.onnx": "model.onnx", "model.json": "model.json"},
        voices=[["ur-ro-M", "اردو، tiny-urdu، مرد", "male", 1]]),
    "ar-jata": dict(repo="Jata-AI/Jata-Talk-Mini", rev=FREE, language="ar", locale="ar-SA",
        name="العربية: Jata Talk Mini", license="CC-BY-NC-4.0 (Jata AI; split into two ONNX models). Not for commercial use.", frontend="fork:ar_jt",
        files={**own(FREE, "ar-jata"), RAW + f"Smit-TV/TinyVocaAndroid/{FREE}/voices/ar-jata/vowels.onnx": "vowels.onnx"},
        voices=[["ar-jt-M", "العربية، Jata، رجل", "male", 0], ["ar-jt-F", "العربية، Jata، امرأة", "female", 1]]),
    "hi-voca10m": dict(repo="RL10x/tiny-voca-hindi", rev=FREE, language="hi", locale="hi-IN",
        name="हिन्दी: tiny-voca-hindi (9.7M), 8 styles", license="CC-BY-4.0 (RL10x; converted to ONNX)", frontend="fork:hi", files=own(FREE, "hi-voca10m"),
        voices=[[f"hi-10m-{v}", f"हिन्दी 10M, {v}", "female", i] for i, v in enumerate("neutral conv happy sad anger fear surprise disgust".split())]),
    "fi-tinyvoca-neural": dict(repo="github.com/Zokker1/tiny-voca-fi-v4", rev=FREE, language="fi", locale="fi-FI",
        name="Suomi: tiny-voca-fi v4", license="Apache-2.0 (Zokker1; converted to ONNX)", frontend="fork:fi", files=own(FREE, "fi-tinyvoca-neural"),
        voices=[["fi-F", "Suomi, nainen", "female", 0], ["fi-M", "Suomi, mies", "male", 1]]),
    "bg-glas": dict(repo="monydochev/bgmtts3-fast", rev=FREE, language="bg", locale="bg-BG",
        name="Български: Глас БГ, 6 гласа", license="CC-BY-4.0 (monydochev, Sebastian Bodza; joined into one ONNX model); stress model and word lists: MIT", frontend="fork:bg",
        files={**own(FREE, "bg-glas"), **{RAW + f"Smit-TV/TinyVocaAndroid/{FREE}/voices/bg-glas/{n}": n for n in
               ("stress.onnx", "vocab.txt", "acronyms_bg.tsv", "acronyms_latin.tsv", "multi_stress.tsv", "schwa_final.txt", "schwa_held.txt")}},
        voices=[["bg-F1", "Български, жена 1", "female", 0], ["bg-M1", "Български, мъж 1", "male", 1], ["bg-F2", "Български, жена 2", "female", 2],
                ["bg-M2", "Български, мъж 2", "male", 3], ["bg-F3", "Български, жена 3", "female", 4], ["bg-M3", "Български, мъж 3", "male", 5]]),
    "de-kartoffel-small-neural": dict(repo="SebastianBodza/Kartoffel-TinyVoca-Small", rev=FREE, requires=["de-kartoffel-neural"], language="de", locale="de-DE",
        name="Deutsch: Kartoffel Small, 73 Stimmen", license="CC-BY-4.0 (Sebastian Bodza; converted to ONNX)", frontend="fork:de_kf",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{FREE}/voices/de-kartoffel-small-neural/{n}": n for n in ("model.onnx", "vocoder.onnx")},
        voices=[[f"de-ks-{v}", f"Deutsch, Kartoffel Small, {dict(f='weiblich', m='männlich', s='Studio')[v[0]]} {v}", dict(f="female", m="male", s="unknown")[v[0]], i]
                for i, v in enumerate(KARTOFFEL) if v != "f04"]),  # f04 was not trained
    **{f"{code}-hansda": dict(repo=f"Hansda/{lang}-voice-compact", rev=FREE, language=code, locale=f"{code}-IN", name=f"{own_name}: Hansda (1M)",
        license="Apache-2.0 (Tamal Hansda; converted to ONNX)" + ("; word list: Google, CC-BY-4.0" if code == "bn" else ""), frontend=f"fork:{code}_ha",
        files={**own(FREE, f"{code}-hansda"), **{RAW + f"Smit-TV/TinyVocaAndroid/{FREE}/voices/bn-hansda/{n}": n for n in ("lexicon.tsv", "g2p.npz") if code == "bn"}},
        voices=[[f"{code}-ha-F", title, "female", 0]]) for code, lang, own_name, title in (
            ("bn", "bengali", "বাংলা", "বাংলা, Hansda, নারী"), ("gu", "gujarati", "ગુજરાતી", "ગુજરાતી, Hansda, સ્ત્રી"),
            ("hi", "hindi", "हिन्दी", "हिन्दी, Hansda, महिला"), ("ml", "malayalam", "മലയാളം", "മലയാളം, Hansda, സ്ത്രീ"))},
    # More of the languages that were there (25 December 2026)
    "pl-glosy2": dict(repo="Damaon/slyszeglosy-v2", rev="af33b53954c3c355599f7d7768f656ea8061a180", language="pl", locale="pl-PL",
        name="Polski: słyszę głosy V2, lektor MC", license="Apache-2.0", frontend="fork:pl",
        files={"onnx/slyszeglosy-v2.onnx": "model.onnx", "onnx/slyszeglosy-v2.json": "model.json"},
        voices=[["pl-glosy2-MC", "Polski, słyszę głosy V2, MC, mężczyzna", "male", 0]]),
    "pl-glosy2-cv": dict(repo="Damaon/slyszeglosy-v2-glosy", rev="bf60483a26d332f5aba73baf96e284bde93788b0", language="pl", locale="pl-PL",
        name="Polski: słyszę głosy V2, 10 głosów z Common Voice", license="Apache-2.0 (recordings: Mozilla Common Voice, CC0)", frontend="fork:pl",
        files={"onnx/slyszeglosy-v2-glosy.onnx": "model.onnx", "onnx/slyszeglosy-v2-glosy.json": "model.json"},
        voices=[[f"pl-glosy2-{v}", f"Polski, {v.capitalize()}, kobieta", "female", i]
                for i, v in enumerate("agata bogna celina daria ewa fela gosia zosia iza jola".split())]),
    "ru-voca": dict(repo="SuhEugene/voca-ru", rev="63981d9159a0e27c5f75f9145f550889b353ec63", language="ru", locale="ru-RU",
        name="Русский: voca-ru", license="Apache-2.0 (SuhEugene). Released for personal and research use.", frontend="ru",
        files={"voca-ru.onnx": "model.onnx", "voca-ru.onnx.json": "model.json"},
        voices=[["ru-voca-F2", "Русский, voca-ru (женский)", "female", 0], ["ru-voca-M2", "Русский, voca-ru (мужской)", "male", 1]]),
    "es-419": dict(repo="github.com/EmmanuelRiveros/tiny-voca-es-419", rev="7adb328fb9f5ff26ef729148d46023a4408359fc", language="es", locale="es-US",
        name="Español (Latinoamérica): tiny-voca-es-419", license="Apache-2.0", frontend="fork:es_la",
        files={RAW + f"EmmanuelRiveros/tiny-voca-es-419/7adb328fb9f5ff26ef729148d46023a4408359fc/site/modelo/tiny-voca-es-419.{e}": f"model.{e}" for e in ("onnx", "json")},
        voices=[["es-la-F", "Español de Latinoamérica, mujer", "female", 0]]),
    "es-latam": dict(repo="github.com/LutheranInstitute/tiny-voca-latam", rev=MORE, language="es", locale="es-US",
        name="Español (Latinoamérica): tiny-voca-latam", license="Apache-2.0 (tiny-voca-es by marcosmaceo); voices æ: GPL-3.0 (Yael Méndez)", frontend="fork:es_lt",
        files=own(MORE, "es-latam"), voices=[["es-lt-F1", "Español de Latinoamérica, æ-F1, mujer", "female", 2], ["es-lt-M1", "Español de Latinoamérica, æ-M1, hombre", "male", 3]]),
    "zh-mix": dict(repo="github.com/huyyxy/tiny-voca-mix", rev="16cab1f25c64ae92d0b62b39ed72bb806a33880c", requires=["en-phonemizer"], language="zh", locale="zh-CN",
        name="中文和英文：tiny-voca-mix", license="Apache-2.0", frontend="fork:zh_mx",
        files={RAW + f"huyyxy/tiny-voca-mix/16cab1f25c64ae92d0b62b39ed72bb806a33880c/web/assets/announcers.{e}": f"model.{e}" for e in ("onnx", "json")},
        voices=[["zh-mix-F", "中文和英文，播音员（女）", "female", 1], ["zh-mix-M", "中文和英文，播音员（男）", "male", 0]]),
    "en-lj": dict(repo="github.com/narendrati-ml/awaaz-lite", rev=MORE, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: awaaz-lite (LJ)", license="Apache-2.0 (converted to ONNX; recordings: LJ Speech, public domain)", frontend="en", files=own(MORE, "en-lj"),
        voices=[["en-lj", "English LJ (female)", "female", 0]]),
    "en-hansda": dict(repo="Hansda/english-voice-compact", rev=MORE, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Hansda (1M)", license="Apache-2.0 (Tamal Hansda; converted to ONNX)", frontend="en", files=own(MORE, "en-hansda"),
        voices=[["en-ha-F", "English, Hansda (female)", "female", 0]]),
    "ja-shitora": dict(repo="pipolll/chibi-tts-shitora", rev=MORE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts-shitora", license="Apache-2.0 (pipolll)", frontend="fork:ja_ch", files=own(MORE, "ja-shitora"),
        voices=[["ja-ch-shitora", "日本語、シトラ (女性)", "female", 2]]),
    "ja-professor": dict(repo="tecra-H/chibi-tts-professor-c", rev=MORE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts-professor-c", license="Apache-2.0 (tecra-H)", frontend="fork:ja_ch", files=own(MORE, "ja-professor"),
        voices=[["ja-ch-professor", "日本語、professor-c (男性)", "male", 2]]),
    "ja-ailog": dict(repo="AILogDev/chibi-tts-ailog", rev=MORE, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts-ailog", license="Apache-2.0 (ailog)", frontend="fork:ja_ch", files=own(MORE, "ja-ailog"),
        voices=[["ja-ch-ailog", "日本語、あいろぐ", "female", 0]]),
    "bn-shobdo": dict(repo="muhib-karim/shobdo", rev=MORE, language="bn", locale="bn-BD",
        name="বাংলা: Shobdo", license="Apache-2.0 (Muhib Karim)", frontend="fork:bn_sh", files=own(MORE, "bn-shobdo"),
        voices=[["bn-sh-BF", "বাংলা, Shobdo, বাংলাদেশ, নারী", "female", 2], ["bn-sh-BM", "বাংলা, Shobdo, বাংলাদেশ, পুরুষ", "male", 3],
                ["bn-sh-IF", "বাংলা, Shobdo, ভারত, নারী", "female", 0], ["bn-sh-IM", "বাংলা, Shobdo, ভারত, পুরুষ", "male", 1]]),
    "ar-halabi": dict(repo="github.com/BenkadourKhaled/tiny-voca", rev=MORE, requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية: tiny-voca, Halabi", license="Apache-2.0 (BenkadourKhaled); recordings: Arabic Speech Corpus (Nawar Halabi), CC-BY-4.0", frontend="fork:ar_hb",
        files=own(MORE, "ar-halabi"), voices=[["ar-hb-M", "العربية، Halabi", "male", 0]]),
    "ja-uchinoko": dict(repo="github.com/uchinoko70/voice-park", rev=NEWEST, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: うちのこLIFE公式ボイス", license="Apache-2.0 (うちのこLIFE公式ボイス, Uchinoko LIFE Voice Models, https://github.com/uchinoko70/voice-park; chibi-tts by Simulacra). "
        "Designed voices of no real person, not for imitating anyone.", frontend="fork:ja_ch", files=own(NEWEST, "ja-uchinoko"),
        voices=[["ja-ch-lowyoung", "日本語、lowyoung (男性)", "male", 2], ["ja-ch-kai", "日本語、kai (男性)", "male", 3], ["ja-ch-shi", "日本語、shi (男性)", "male", 4],
                ["ja-ch-masaki", "日本語、masaki (男性)", "male", 5], ["ja-ch-sae", "日本語、sae (女性)", "female", 6]]),
    "ja-suzu": dict(repo="github.com/uchinoko70/voice-park", rev=NEWEST, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: うちのこLIFE公式ボイス、すず", license="Apache-2.0 (うちのこLIFE公式ボイス, Uchinoko LIFE Voice Models, https://github.com/uchinoko70/voice-park; chibi-tts by Simulacra). "
        "A designed voice of no real person, not for imitating anyone.", frontend="fork:ja_ch", files=own(NEWEST, "ja-suzu"),
        voices=[["ja-ch-suzu", "日本語、すず (女性)", "female", 2]]),
    "ja-fuuka-sin": dict(repo="github.com/uchinoko70/voice-park", rev=SEVEN, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: うちのこLIFE公式ボイス、fuukaとsin", license="Apache-2.0 (うちのこLIFE公式ボイス, Uchinoko LIFE Voice Models, https://github.com/uchinoko70/voice-park; chibi-tts by Simulacra). "
        "Designed voices of no real person, not for imitating anyone.", frontend="fork:ja_ch", files=licensed(SEVEN, "ja-fuuka-sin"),
        voices=[["ja-ch-fuuka", "日本語、fuuka (女性)", "female", 7], ["ja-ch-sin", "日本語、sin (男性)", "male", 8]]),
    # 28 December 2026. The two K2-3481 models of tiny-voca took their noise from outside: scripts/inner_noise.py
    "ja-mirai": dict(repo="github.com/uchinoko70/voice-park", rev="v1.7.1", requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: うちのこLIFE公式ボイス、mirai", license="Apache-2.0 (うちのこLIFE公式ボイス, Uchinoko LIFE Voice Models, https://github.com/uchinoko70/voice-park; chibi-tts by Simulacra). "
        "A designed voice of no real person, not for imitating anyone.", frontend="fork:ja_ch", files=resources("ja-mirai", *NOTICES),
        voices=[["ja-ch-mirai", "日本語、mirai (女性)", "female", 9]]),
    "ja-shiori": dict(repo="github.com/libratechw/shiori-for-chibi-tts", rev="13193506d478abd51b7b313e4ce286e6dc603a6e", requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: しおり（Shiori）", license="Apache-2.0 (libratechw; chibi-tts by Simulacra). A designed voice of no real person", frontend="fork:ja_ch",
        files=resources("ja-shiori", *NOTICES), voices=[["ja-ch-shiori", "日本語、しおり (女性)", "female", 2]]),
    "ja-k2-3481": dict(repo="uezo/maid-k2-3481-chibi-tts", rev="2292b1cd5ee37b0d00de0b29c5b33f7c34a52d25", requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: AIメイド K2-3481", license="Apache-2.0 (uezo; chibi-tts by Simulacra). A designed voice of no real person", frontend="fork:ja_ch",
        files=resources("ja-k2-3481", *NOTICES), voices=[["ja-ch-k2-3481", "日本語、K2-3481 (女性)", "female", 0]]),
    "en-k2-3481": dict(repo="uezo/maid-k2-3481-tiny-voca", rev="87afe045b02750fa9777017bde74c116b662bf03", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: AI Maid K2-3481", license="Apache-2.0 (uezo; based on tiny-voca by n4ze3m). A designed voice of no real person", frontend="en",
        files=resources("en-k2-3481", *NOTICES), voices=[["en-k2-3481", "English K2-3481 (female)", "female", 0]]),
    "zh-k2-3481": dict(repo="uezo/maid-k2-3481-tiny-voca", rev="87afe045b02750fa9777017bde74c116b662bf03", language="zh", locale="zh-CN",
        name="中文：AI女仆 K2-3481", license="Apache-2.0 (uezo; based on tiny-voca-zh by xiaoliukuailiu). A designed voice of no real person", frontend="fork:zh_wa",
        files=resources("zh-k2-3481", *NOTICES), voices=[["zh-k2-3481", "中文，K2-3481（女）", "female", 0]]),
    # new front ends: older versions of the app and of the add-on do not show these voices
    # its seventh input, "formant", stays at 1: scripts/fixed_input.py
    "ml-jahnavi": dict(repo="Aslamsdm/malayalam-tiny-voca", rev="605904562cec6ed0b3df74af549a46e4f2fe6e6c", language="ml", locale="ml-IN", name="മലയാളം: Jahnavi",
        license="CC BY-SA 4.0 (AslamSDM; trained on synthetic speech by Tamal Hansda, from the Jahnavi voice of Maya Research; based on tiny-voca by n4ze3m)", frontend="fork:ml_ja",
        files=resources("ml-jahnavi", *NOTICES, "LICENSE-CC-BY-SA-4.0.txt"), voices=[["ml-jahnavi", "മലയാളം, Jahnavi (സ്ത്രീ)", "female", 0]]),
    "zh-mili": dict(repo="kevinzhow/mili-tts", rev="2ce03313c96a015a598147b599273d0158c1696f", language="zh", locale="zh-CN", name="中文：Mili（つくよみちゃん）",
        license="Tsukuyomi-chan Corpus Terms (voice: Rei Yumesaki, https://tyc.rei-yumesaki.net/); model by kevinzhow, Apache-2.0. Do not use the speech to attack or criticize people, "
        "to support or oppose politics, religions or ideologies, for strong content without an age restriction, or as voice material for others.", frontend="fork:zh_mi",
        files=resources("zh-mili", *NOTICES), voices=[["zh-mili", "中文，Mili（女）", "female", 0]]),
    "zh-suqing": dict(repo="kevinzhow/mili-tts", rev=MILI, language="zh", locale="zh-CN", name="中文：mili-tts，苏晴",
        license="Apache-2.0 (kevinzhow); learned from Qwen3-TTS, Apache-2.0 (a synthetic voice)", frontend="fork:zh_mi",
        files=resources("zh-suqing", *NOTICES), voices=[["zh-suqing", "中文，苏晴 Suqing（女）", "female", 0]]),
    "zh-luchuan": dict(repo="kevinzhow/mili-tts", rev=MILI, language="zh", locale="zh-CN", name="中文：mili-tts，陆川",
        license="Apache-2.0 (kevinzhow); learned from Qwen3-TTS, Apache-2.0 (a synthetic voice)", frontend="fork:zh_mi",
        files=resources("zh-luchuan", *NOTICES), voices=[["zh-luchuan", "中文，陆川 Luchuan（男）", "male", 0]]),
    "zh-linxi": dict(repo="kevinzhow/mili-tts", rev=MILI, language="zh", locale="zh-CN", name="中文：mili-tts，林溪",
        license="Apache-2.0 (kevinzhow); learned from Qwen3-TTS, Apache-2.0 (a synthetic voice)", frontend="fork:zh_mi",
        files=resources("zh-linxi", *NOTICES), voices=[["zh-linxi", "中文，林溪 Linxi（女）", "female", 0]]),
    "en-pico": dict(repo="SebastianBodza/tiny-voca-pico", rev="0cdef45260db22392ffc04f8e8e4f51ad56cdfac", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: tiny-voca-pico, faster (F2, M2)", license="Apache-2.0 (Sebastian Bodza; based on tiny-voca by n4ze3m, Apache-2.0)", frontend="en",
        files=resources("en-pico", "NOTICE.txt", "LICENSE", model=("model.onnx", "config.json")),
        voices=[["en-pico-F2", "English F2 pico (female)", "female", 0], ["en-pico-M2", "English M2 pico (male)", "male", 1]]),
    # better versions of the voices above: new ids, because the files of an id never change
    **{f"zh-{i}2": dict(repo="kevinzhow/mili-tts", rev=MILI2, language="zh", locale="zh-CN", name=f"中文：mili-tts，{name}（第2版）",
        license="Apache-2.0 (kevinzhow); learned from Qwen3-TTS, Apache-2.0 (a synthetic voice)", frontend="fork:zh_mi",
        files=resources(f"zh-{i}2", *NOTICES), voices=[[f"zh-{i}2", f"中文，{name} {i.title()} 2（{'女' if g == 'female' else '男'}）", g, 0]])
       for i, name, g in (("suqing", "苏晴", "female"), ("luchuan", "陆川", "male"), ("linxi", "林溪", "female"))},
    "en-pico2": dict(repo="SebastianBodza/tiny-voca-pico", rev="af3ca250b7df333be165d4da9eef2452eb689da5", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: tiny-voca-pico, version 2 (F2, M2)", license="Apache-2.0 (Sebastian Bodza; based on tiny-voca by n4ze3m, Apache-2.0)", frontend="en",
        files=resources("en-pico2", "NOTICE.txt", "LICENSE", model=("model.onnx", "config.json")),
        voices=[["en-pico2-F2", "English F2 pico 2 (female)", "female", 0], ["en-pico2-M2", "English M2 pico 2 (male)", "male", 1]]),
    "en-pico3": dict(repo="SebastianBodza/tiny-voca-pico", rev="dcd5fc05d7ddaf371c852f605ed3a83ef7455b1b", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: tiny-voca-pico, version 3 (F2, M2)", license="Apache-2.0 (Sebastian Bodza; based on tiny-voca by n4ze3m, Apache-2.0)", frontend="en",
        files=resources("en-pico3", "NOTICE.txt", "LICENSE", model=("model.onnx", "config.json")),
        voices=[["en-pico3-F2", "English F2 pico 3 (female)", "female", 0], ["en-pico3-M2", "English M2 pico 3 (male)", "male", 1]]),
    "zh-song2": dict(repo="songLucasXXX/tiny-voca-zh", rev="06c0c2df69af2c5aa8d700e434c714669eb56212", language="zh", locale="zh-CN",
        name="中文：tiny-voca-zh（songLucas，第2版）", license="Apache-2.0 (songLucasXXX)", frontend="fork:zh", files=resources("zh-song2", *NOTICES),
        voices=[["zh-so2-F", "中文，Lucas 2（女）", "female", 0], ["zh-so2-M", "中文，Lucas 2（男）", "male", 1]]),
    "ur-tinyvoca2": dict(repo="oddadmix/tiny-voca-urdu-v2", rev="7ce3b2485ef0cd526f6695d87dcf7c18daebcd92", language="ur", locale="ur-PK",
        name="اردو: tiny-voca-urdu-v2", license="Apache-2.0 (oddadmix)", frontend="fork:ur_v2", needs={"fork:ur_v2": 1}, files=resources("ur-tinyvoca2", *NOTICES),
        voices=[["ur2-F", "اردو، خاتون 2", "female", 1], ["ur2-M", "اردو، مرد 2", "male", 0]]),
    # its words are those of de-kartoffel-neural, where the front end looks for them
    "de-kartoffel2-neural": dict(repo="SebastianBodza/Kartoffel-TinyVoca-Nano", rev="4e3b377dc0228210e5d05a4d775f3dd297d9fe18", requires=["de-kartoffel-neural"], language="de", locale="de-DE",
        name="Deutsch: Kartoffel Nano 0.3.4, 74 Stimmen", license="CC-BY-4.0 (Sebastian Bodza)", frontend="fork:de_kf",
        files=resources("de-kartoffel2-neural", "NOTICE.txt", model=("model.onnx", "vocoder.onnx")),
        voices=[[f"de-kf2-{v}", f"Deutsch, Kartoffel Nano 0.3.4, {dict(f='weiblich', m='männlich', s='Studio')[v[0]]} {v}", dict(f="female", m="male", s="unknown")[v[0]], i]
                for i, v in enumerate(KARTOFFEL)]),
    **{f"zh-tw-{i}": dict(repo="Jakevin/luroufan-tts", rev="a555dd9e06f938a77873f555cffdbb71d2d78302", language="zh", locale="zh-TW", name=f"中文（台灣）：luroufan-tts，{name}",
        license="Apache-2.0 (Jakevin); recordings: Common Voice, CC0-1.0", frontend="fork:zh_mi",
        files=resources(f"zh-tw-{i}", *NOTICES), voices=[[f"zh-tw-{i}", f"中文（台灣），luroufan（{name[0]}）", g, 0]])
       for i, name, g in (("woman", "女聲", "female"), ("man", "男聲", "male"))},
    # the list of words of th-xajja by itself, for the later Thai voices
    "th-words": dict(repo="Eggchad/xajja-tts", rev=THAI, hidden=True, language="th", locale="th-TH", name="ไทย: words of Xajja",
        license="CC BY-SA 4.0 (Wiktionary contributors, FastThaiG2P, Xajja TTS)",
        files={f"{RESOURCES}th-xajja.{n}": n for n in ("words.txt.gz", "LICENSE.txt")}),
    **{f"th-{i}": dict(repo=f"Eggchad/xajja-1-{i}", rev=rev, requires=["th-words"], language="th", locale="th-TH", name=f"ไทย: Xajja 1 {i.title()} ({name})", needs={"fork:th": 2},
        license="Apache-2.0 (Eggchad; synthetic voice, learned from VoxCPM2)", frontend="fork:th", files=resources(f"th-{i}", *NOTICES),
        voices=[[f"th-{i}{end}", f"ไทย, {i.title()}{', ' + feeling if feeling else ''} (ชาย)", "male", k] for k, (end, feeling) in enumerate((("", ""), ("-sad", "เศร้า"), ("-excited", "ตื่นเต้น"), ("-scolding", "ดุ")))])
       for i, name, rev in (("kangwan", "กังวาน", "037882617a9e752359da253fa9acf103b3942e8d"), ("anu", "อณู", "c5198a8becf30f9ce4f07875f70055354109bbd7"))},
    "en-narrator": dict(repo="github.com/Smit-TV/TinyVocaResources", rev="voices-1", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: male narrator", license="Free license, for non-commercial use only. Made by Smit TV with Tiny Voca Voice Creator; source: VoxCPM2", frontend="en",
        files=resources("en-narrator", "NOTICE.txt"), voices=[["en-narrator", "English narrator (male)", "male", 0]]),
    # The Sakhiya voices: the author's files as they are (their licence wants that), joined by two small files of our own: scripts/make_sakhiya_sound.py
    "ne-words": dict(repo="github.com/NikitHamal/Sakhiya", rev="6ac37e8", language="ne", hidden=True, name="नेपाली: Sakhiya, English words",
        license="MIT (Nikit Hamal)", files=resources("ne-words", "english.lex", "LICENSE.txt", model=())),
    "ne-sakhiya": dict(repo="NikitHamal/sakhiya-laya", rev="7f7c4b0b38d298c0b344ca2a76ad866152c85dfe", requires=["ne-words"], language="ne", locale="ne-NP", needs={"engine": 2}, name="नेपाली: Sakhiya Laya",
        license=SAKHIYA, frontend="fork:ne", files=resources("ne-sakhiya", *CHAIN), voices=[["ne-sakhiya", "नेपाली, Sakhiya (महिला)", "female", 0]]),
    "ne-sakhiya-v2": dict(repo="NikitHamal/sakhiya-laya-v2", rev="4ebfc1e77c515d9fb02a584b781a9699bdf9d09d", requires=["ne-words"], language="ne", locale="ne-NP", needs={"engine": 2}, name="नेपाली: Sakhiya Laya v2",
        license=SAKHIYA, frontend="fork:ne", files=resources("ne-sakhiya-v2", *CHAIN), voices=[["ne-sakhiya-v2", "नेपाली, Sakhiya v2 (महिला)", "female", 0]]),
    "ne-sakhiya-bi": dict(repo="NikitHamal/sakhiya-laya-bi", rev="f7e59dd2a4b1c0fc4c55a6b00ff082c064cde2c5", requires=["ne-words"], language="ne", locale="ne-NP", needs={"engine": 2}, name="नेपाली: Sakhiya Laya Bilingual",
        license=SAKHIYA, frontend="fork:ne_bi", files=resources("ne-sakhiya-bi", *CHAIN), voices=[["ne-sakhiya-bi", "नेपाली र English, Sakhiya (महिला)", "female", 0]]),
    "en-sakhiya": dict(repo="NikitHamal/sakhiya-laya-en", rev="906fecfdc1231591c161a0c09ef2fe3c6658df6b", requires=["en-phonemizer"], language="en", locale="en-US", needs={"engine": 2}, name="English: Sakhiya Laya EN",
        license=SAKHIYA, frontend="en", files=resources("en-sakhiya", *CHAIN), voices=[["en-sakhiya", "English Sakhiya (female)", "female", 0]]),
    # Indonesian: the author's own 4-bit model, which is as fast as the other one and half its size
    "id-tinyvoca": dict(repo="kudaliar/tiny-voca-id", rev="337fd3010c18eec705265ad768805a0e9db6f19f", language="id", locale="id-ID",
        name="Bahasa Indonesia: tiny-voca-id", license="Apache-2.0 (the tiny-voca-id contributors; synthetic voices)", frontend="fork:id",
        files={"model-q4.onnx": "model.onnx", "model.json": "model.json"},
        voices=[["id-PR1", "Bahasa Indonesia, PR1 (perempuan)", "female", 0], ["id-LK1", "Bahasa Indonesia, LK1 (laki-laki)", "male", 1],
                ["id-AP1", "Bahasa Indonesia, AP1 (anak perempuan)", "female", 2], ["id-AL1", "Bahasa Indonesia, AL1 (anak laki-laki)", "male", 3]]),
    # Thai; converted by scripts/convert_xajja.py, with its list of words
    "th-xajja": dict(repo="Eggchad/xajja-tts", rev=THAI, language="th", locale="th-TH", name="ไทย: Xajja TTS (สัจจะ)",
        license="Apache-2.0 (Xajja TTS project; synthetic voice). List of words: CC BY-SA 4.0 (Wiktionary contributors, FastThaiG2P, Xajja TTS)", frontend="fork:th",
        files=licensed(THAI, "th-xajja", "words.txt.gz"),
        voices=[["th-xajja", "ไทย, Xajja (ชาย)", "male", 0]]),
    # chibi-zh; converted by scripts/convert_chibi.py
    "zh-chibi-zh": dict(repo="github.com/vorojar/chibi-zh", rev=SEVEN, language="zh", locale="zh-CN", name="中文：chibi-zh",
        license="Apache-2.0 (vorojar; chibi-tts by Simulacra)", frontend="fork:zh_cz", files=licensed(SEVEN, "zh-chibi-zh"),
        voices=[["zh-chibi-design", "中文，chibi-zh（男）", "male", 0]]),
    "ja-oneesan": dict(repo="github.com/sorafjah/tts", rev=NEWEST, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: おねえさん", license="Apache-2.0 (sorafjah; chibi-tts by Simulacra)", frontend="fork:ja_ch", files=own(NEWEST, "ja-oneesan"),
        voices=[["ja-ch-oneesan", "日本語、おねえさん (女性)", "female", 2]]),
    "ja-sasayaki": dict(repo="github.com/sorafjah/tts", rev=NEWEST, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: ささやき", license="Apache-2.0 (sorafjah; chibi-tts by Simulacra)", frontend="fork:ja_ch", files=own(NEWEST, "ja-sasayaki"),
        voices=[["ja-ch-sasayaki", "日本語、ささやき (女性)", "female", 2]]),
    # WariHima's Mean-Style Tiny-VOCA, voices of the JVNV corpus; converted by scripts/convert_mean_style.py
    **{f"ja-jvnv-{v.lower()}": dict(repo="WariHima/Mean-Style_Tiny-VOCA", rev=JVNV, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name=f"日本語: Mean-Style, JVNV {v}", license="CC BY-SA 4.0 (WariHima; recordings: JVNV corpus; converted to ONNX and changed: see SOURCE.txt beside the model)",
        frontend="fork:ja_ms", files=own(JVNV, f"ja-jvnv-{v.lower()}"),
        voices=[[f"ja-ms-{v}", f"日本語、JVNV {v} ({kind})", "female" if v[0] == "F" else "male", 0]]) for v, kind in (("F1", "女性"), ("F2", "女性"), ("M1", "男性"), ("M2", "男性"))},
    "zh-yuanqi": dict(repo="github.com/SwufeFox/chibi-cn-tts", rev=YUANQI, language="zh", locale="zh-CN",
        name="中文：chibi-cn-tts", license="Apache-2.0 (SwufeFox; chibi-tts by Simulacra)", frontend="fork:zh_yq", files=own(YUANQI, "zh-yuanqi"),
        voices=[["zh-yq-F", "中文，元气（女）", "female", 0]]),
    "ar-hadith": dict(repo="github.com/famashines/hadith-tts", rev="v0.3.1", requires=["ar-diacritizer"], language="ar", locale="ar-001",
        name="العربية الفصحى: hadith-tts", license="Apache-2.0 (famashines); recordings of the first voice: ClArTTS (MBZUAI), CC-BY-4.0", frontend="fork:ar_hd",
        files={GH + f"famashines/hadith-tts/releases/download/v0.3.1/hadith-tts-0.3.0.{e}": f"model.{e}" for e in ("onnx", "json")},
        voices=[["ar-hd-clartts", "العربية الفصحى، ClArTTS", "male", 0], ["ar-hd-b1", "العربية الفصحى، B1", "male", 1]]),
    "es-mx1": dict(repo="github.com/larsboesen-prog/tiny-speech", rev=NEWEST, language="es", locale="es-MX",
        name="Español (México): MX1", license="Apache-2.0 (tiny-speech; a designed voice of no real person)", frontend="fork:es_mx", files=own(NEWEST, "es-mx1"),
        voices=[["es-mx1", "Español de México, MX1, hombre", "male", 0]]),
    "en-mx1": dict(repo="github.com/larsboesen-prog/tiny-speech", rev=NEWEST, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: MX1", license="Apache-2.0 (tiny-speech; a designed voice of no real person)", frontend="en",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{NEWEST}/voices/es-mx1/{n}": m for n, m in (("model.onnx", "model.onnx"), ("english.json", "model.json"))},
        voices=[["en-mx1", "English MX1, the voice of Mexican Spanish (male)", "male", 0]]),
    # github.com/andrijaster/small_tts: 88 voices of one model, converted by scripts/convert_voca3.py; the accents of Serbian by scripts/pack_accents.py
    "small-tts": dict(repo="github.com/andrijaster/small_tts", rev=MIDNIGHT, hidden=True, language="sr", locale="sr-RS", name="small_tts", license=SMALL_LICENSE + "see its licence",
        files={RAW + f"Smit-TV/TinyVocaAndroid/{MIDNIGHT}/voices/small-tts/{n}": n for n in ("model.onnx", "MODEL_LICENSE.md")}),
    "sr-accents": dict(repo="github.com/andrijaster/small_tts", rev=MIDNIGHT, hidden=True, language="sr", locale="sr-RS", name="Serbian accent dictionary",
        license="CC BY-SA 4.0 (Factory Group; from srLex 1.3 by Nikola Ljubešić, and Wiktionary; packed)", files={RAW + f"Smit-TV/TinyVocaAndroid/{MIDNIGHT}/voices/sr-accents/accents.bin": "accents.bin"}),
    **{f"{language}-small": small(language) for language in SMALL},
    # https://github.com/limura/NovelSpeaker-VoiceCatalog: one chibi-tts model for each voice, kept in 4 bits by scripts/pack_int4.py
    **{f"ja-koto-{k}": dict(repo="github.com/limura/NovelSpeaker-VoiceCatalog", rev=MIDNIGHT, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name=f"日本語: ことせかい、{dict(f='女性', m='男性')[k[0]]} {v}", license="Apache-2.0 (ことせかい 音声カタログ, limura; chibi-tts by Simulacra). A synthetic voice of no real person, not for imitating anyone.",
        frontend="fork:ja_ch", files=own(MIDNIGHT, f"ja-koto-{k}"),
        voices=[[f"ja-koto-{k}", f"日本語、ことせかい {v} ({dict(f='女性', m='男性')[k[0]]})", dict(f="female", m="male")[k[0]], 0]]) for k, v in KOTO.items()},
    "ja-professor-f": dict(repo="tecra-H/chibi-tts-female-professor-c", rev=MIDNIGHT, requires=["ja-yomi"], language="ja", locale="ja-JP",
        name="日本語: chibi-tts-female-professor-c", license="CC BY 4.0 (tecra-H, https://huggingface.co/tecra-H/chibi-tts-female-professor-c; chibi-tts by Simulacra, Apache-2.0; converted to ONNX)",
        frontend="fork:ja_ch", files=own(MIDNIGHT, "ja-professor-f"), voices=[["ja-ch-professor-f", "日本語、female-professor-c (女性)", "female", 2]]),
    "uz-lumo": dict(repo="repli-ai/lumo-uzbek-tts", rev=MIDNIGHT, language="uz", locale="uz-UZ",
        name="Oʻzbekcha: Lumo, 4 ovoz", license="Apache-2.0 (Basyra Agent; converted to ONNX)", frontend="fork:uz_na", files=own(MIDNIGHT, "uz-lumo"),
        voices=[["uz-lu-nilufar", "Oʻzbekcha, Lumo, Nilufar", "female", 1], ["uz-lu-madina", "Oʻzbekcha, Lumo, Madina", "female", 2],
                ["uz-lu-jasur", "Oʻzbekcha, Lumo, Jasur", "male", 0], ["uz-lu-bekzod", "Oʻzbekcha, Lumo, Bekzod", "male", 3]]),
    "uz-gapiring": dict(repo="islomov/gapi-uz-gapiring-nano-v1", rev=MIDNIGHT, language="uz", locale="uz-UZ",
        name="Oʻzbekcha: Gapiring Nano", license="CC-BY-4.0 (islomov; tiny-voca, Apache-2.0; weights in 16 bits)", frontend="fork:uz_ga", files=own(MIDNIGHT, "uz-gapiring"),
        voices=[["uz-ga-f1", "Oʻzbekcha, Gapiring Nano (ayol)", "female", 0]]),
    "en-parlando": dict(repo="DanielSuncost/parlando-5m", rev=MIDNIGHT, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Parlando 5M", license="Apache-2.0 (DanielSuncost; its neutral style only, weights in 16 bits)", frontend="en", files=own(MIDNIGHT, "en-parlando"),
        voices=[["en-pa-F1", "English Parlando F1 (female)", "female", 0], ["en-pa-F2", "English Parlando F2 (female)", "female", 1], ["en-pa-M1", "English Parlando M1 (male)", "male", 2]]),
    "en-sarah": dict(repo="github.com/RustyDrops/esp32s3-tts", rev=MIDNIGHT, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: esp32s3-tts, Sarah", license="Apache-2.0 (RustyDrops; converted to ONNX)", frontend="en", files=own(MIDNIGHT, "en-sarah"),
        voices=[["en-es-sarah", "English Sarah (female)", "female", 0]]),
    # github.com/lucasavila00/aula-voice: tiny-voca with a sound-making part of its own. George's has its equalizer in it (scripts/equalize_george.py).
    "en-aula-emma": dict(repo=AULA, rev="v0.2.13", requires=["en-phonemizer"], language="en", locale="en-GB",
        name="English (UK): aula-voice, Emma", license="Apache-2.0 (Lucas Ávila); learned from Kokoro-82M, Apache-2.0", frontend="fork:en_em",
        files=aula("v0.2.13"), voices=[["en-au-emma", "English UK, aula Emma (female)", "female", 0]]),
    "en-aula-george": dict(repo=AULA, rev=GEORGE, requires=["en-phonemizer"], language="en", locale="en-GB",
        name="English (UK): aula-voice, George", license="Apache-2.0 (Lucas Ávila); learned from Ming-3.0-tts, MIT (inclusionAI)", frontend="fork:en_au",
        files=own(GEORGE, "en-aula-george"), voices=[["en-au-george", "English UK, aula George (male)", "male", 0]]),
    "es-aula": dict(repo=AULA, rev="v0.0.4-es-419", language="es", locale="es-US",
        name="Español (Latinoamérica): aula-voice, Dora", license="Apache-2.0 (Lucas Ávila); learned from Kokoro-82M, Apache-2.0", frontend="fork:es_au",
        files=aula("v0.0.4-es-419"), voices=[["es-au-dora", "Español de Latinoamérica, Dora, mujer", "female", 0]]),
    "pt-aula": dict(repo=AULA, rev="v0.0.3-pt-br", language="pt", locale="pt-BR",
        name="Português (Brasil): aula-voice, Dora", license="Apache-2.0 (Lucas Ávila); learned from Kokoro-82M, Apache-2.0", frontend="fork:pt_au",
        files=aula("v0.0.3-pt-br"), voices=[["pt-au-dora", "Português do Brasil, Dora (feminina)", "female", 0]]),
    "en-kokoro-hd": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=HD, language="en", locale="en-US", requires=["en-phonemizer"],
        name="English HD: Jessica, Adam", license="Apache-2.0", frontend="en", files=own(HD, "en-kokoro-hd", parts=True),
        voices=[["en-jessicaHD", "English Jessica HD (female)", "female", 0], ["en-adamHD", "English Adam HD (male)", "male", 1]]),
    # Not a voice: makes the sound of any voice smoother, where the voice settings ask for it (scripts/make_vocos.py)
    "vocos": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=VOCOS, hidden=True, language="en", locale="en-US",
        name="Vocos", license="MIT (charactr/vocos-mel-24khz)", files={RAW + f"Smit-TV/TinyVocaAndroid/{VOCOS}/voices/vocos/model.onnx": "model.onnx"}),
    "en-emma": extra("en-emma", "en", "English: Emma", "English Emma (female)", "Emma"),
    "ru-emma": extra("ru-emma", "ru", "Русский: Emma", "Русский, Emma (женский)", "Emma"),
    "en-ada": dict(repo="abishek-aiml/ada-tts-english-4.5m", rev="54cf27ca172048f34ea69c177cee9bdcc6af8311", requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: Ada", license="Apache-2.0 (abishek-aiml); a designed voice, learned from Qwen3-TTS", frontend="en",
        files={"model.onnx": "model.onnx", "config.json": "model.json"},
        voices=[["en-ada", "English Ada (female)", "female", 0]]),  # its other three styles are hardly different, as its author says
    "en-john-anastasia": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=OWN, requires=["en-phonemizer"], language="en", locale="en-US",
        name="English: John, Anastasia", license=FREE_NC + "Based on tiny-voca (n4ze3m, Apache-2.0)", frontend="en", files=licensed(OWN, "en-john-anastasia"),
        voices=[["en-anastasia", "English Anastasia (female)", "female", 0], ["en-john", "English John (male)", "male", 1]]),
    "ru-denis-nastya": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=OWN, language="ru", locale="ru-RU",
        name="Русский: Денис, Настя", license=FREE_NC + "Based on tiny-voca-ru (egnch, Apache-2.0)", frontend="ru", files=licensed(OWN, "ru-denis-nastya"),
        voices=[["ru-nastya", "Русский, Настя (женский)", "female", 0], ["ru-denis", "Русский, Денис (мужской)", "male", 1]]),
    "ru-elena-soboleva": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=ELENA, language="ru", locale="ru-RU", name="Русский: Елена Соболева",
        license="GPL-3.0. Made from the recordings of the RHVoice voice created by Никита Харламов (Nikita Kharlamov), with his permission; based on tiny-voca-ru (egnch, Apache-2.0)",
        frontend="ru", files={**own(ELENA, "ru-elena-soboleva"), RAW + f"Smit-TV/TinyVocaAndroid/{ELENA}/voices/ru-elena-soboleva/LICENSE.txt": "LICENSE.txt"},
        voices=[["ru-elena-soboleva", "Русский, Елена Соболева (женский)", "female", 0]]),
    "ru-phoebe": extra("ru-phoebe", "ru", "Русский: Phoebe", "Русский, Phoebe (женский)", "Phoebe", commit=RU_PHOEBE),
    "en-phoebe-hd6": extra("en-phoebe-hd6", "en", "English HD: Phoebe 6 (newest, fastest)", "English Phoebe HD 6 (female)", "Phoebe", parts=True),
    "en-phoebe-hd5": extra("en-phoebe-hd5", "en", "English HD: Phoebe 5", "English Phoebe HD 5 (female)", "Phoebe", parts=True),
    "en-phoebe-hd4": extra("en-phoebe-hd4", "en", "English HD: Phoebe 4", "English Phoebe HD 4 (female)", "Phoebe", parts=True),
    "en-phoebe-hd3": extra("en-phoebe-hd3", "en", "English HD: Phoebe 3", "English Phoebe HD 3 (female)", "Phoebe"),
    "en-phoebe-hd2": extra("en-phoebe-hd2", "en", "English HD: Phoebe 2", "English Phoebe HD 2 (female)", "Phoebe"),
    "en-phoebe-hd1": extra("en-phoebe-hd1", "en", "English HD: Phoebe 1 (first, largest)", "English Phoebe HD 1 (female)", "Phoebe"),
    "en-phoebe": extra("en-phoebe", "en", "English: Phoebe", "English Phoebe (female)", "Phoebe"),
}
