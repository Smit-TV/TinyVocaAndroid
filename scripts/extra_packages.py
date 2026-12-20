"""Voice packages the APK offers beyond the Linda add-on's catalog. Each was checked: its ONNX graph
takes the standard tiny-voca inputs and its text front end is in python/tvf/frontends (read for
network access, programs run and eval/exec before it was added). rev: pinned by hf_packages.py."""

STYLES = lambda prefix, lang_name: [  # noqa: E731  (the 8 styles of oddadmix's multi-voice models)
    [f"{prefix}-a000", f"{lang_name} Assistant (female)", "female", 0], [f"{prefix}-am6", f"{lang_name} Assistant (male)", "male", 1],
    [f"{prefix}-nf2", f"{lang_name} News (female)", "female", 2], [f"{prefix}-nm2", f"{lang_name} News (male)", "male", 3],
    [f"{prefix}-sf1", f"{lang_name} Story (female)", "female", 4], [f"{prefix}-sm3", f"{lang_name} Story (male)", "male", 5],
    [f"{prefix}-pf4", f"{lang_name} Promo (female)", "female", 6], [f"{prefix}-pm2", f"{lang_name} Promo (male)", "male", 7]]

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
}
