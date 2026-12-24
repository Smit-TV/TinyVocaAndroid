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
SAMPLES_COMMIT = NEW or HD
# Emma and Phoebe are in a repository of their own, with their samples (at EXTRA_SAMPLES).
EXTRA_SAMPLES = "3325eee4972b9fb94380a9f0b1db48c420885501"
EXTRA_REPO, EXTRA = "Smit-TV/tinyvoca-extra-voices", "342b62469d5146540d574fd5a761fbec2b0dd999"


def own(commit, voice, parts=False, repo="Smit-TV/TinyVocaAndroid"):
    base = RAW + f"{repo}/{commit}/voices/{voice}/"
    names = ["model.onnx", "decoder.onnx", "model.json"] if parts else ["model.onnx", "model.json"]  # parts: the HD voices
    return {base + n: n for n in names}

def extra(voice, language, name, speaker, trained_on, parts=False):
    locale, base, more = ("en-US", "tiny-voca", {"requires": ["en-phonemizer"]}) if language == "en" else ("ru-RU", "tiny-voca-ru", {})
    return dict(repo="github.com/" + EXTRA_REPO, rev=EXTRA, language=language, locale=locale, name=name, **more,
        license="No license granted. For personal use only, please don't redistribute. "
                f"Fine-tuned from {base} on synthetic speech from Microsoft's {trained_on} voice. Not affiliated with Microsoft.",
        frontend=language, files=own(EXTRA, voice, parts, EXTRA_REPO), voices=[[voice, speaker, "female", 0]])


OWN_BE = RAW + f"Smit-TV/TinyVocaAndroid/{NEW}/voices/be-g2p/"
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
    "en-kokoro-hd": dict(repo="github.com/Smit-TV/TinyVocaAndroid", rev=HD, language="en", locale="en-US", requires=["en-phonemizer"],
        name="English HD: Jessica, Adam", license="Apache-2.0", frontend="en", files=own(HD, "en-kokoro-hd", parts=True),
        voices=[["en-jessicaHD", "English Jessica HD (female)", "female", 0], ["en-adamHD", "English Adam HD (male)", "male", 1]]),
    "en-emma": extra("en-emma", "en", "English: Emma", "English Emma (female)", "Emma"),
    "ru-emma": extra("ru-emma", "ru", "Русский: Emma", "Русский, Emma (женский)", "Emma"),
    "en-phoebe-hd6": extra("en-phoebe-hd6", "en", "English HD: Phoebe 6 (newest, fastest)", "English Phoebe HD 6 (female)", "Phoebe", parts=True),
    "en-phoebe-hd5": extra("en-phoebe-hd5", "en", "English HD: Phoebe 5", "English Phoebe HD 5 (female)", "Phoebe", parts=True),
    "en-phoebe-hd4": extra("en-phoebe-hd4", "en", "English HD: Phoebe 4", "English Phoebe HD 4 (female)", "Phoebe", parts=True),
    "en-phoebe-hd3": extra("en-phoebe-hd3", "en", "English HD: Phoebe 3", "English Phoebe HD 3 (female)", "Phoebe"),
    "en-phoebe-hd2": extra("en-phoebe-hd2", "en", "English HD: Phoebe 2", "English Phoebe HD 2 (female)", "Phoebe"),
    "en-phoebe-hd1": extra("en-phoebe-hd1", "en", "English HD: Phoebe 1 (first, largest)", "English Phoebe HD 1 (female)", "Phoebe"),
    "en-phoebe": extra("en-phoebe", "en", "English: Phoebe", "English Phoebe (female)", "Phoebe"),
}
