"""The Korean, Japanese, Belarusian and one of the Chinese text front ends are JavaScript: Kotlin (JsFrontEnd.kt) runs them in Android's
JavaScript sandbox, a process of its own without network or files. Tests on a PC replace `run`."""
import json


def run(language: str, text: str) -> str:
    from java import jclass
    return str(jclass("org.tinyvoca.fast.JsFrontEnd").read(language, text))


def tokens(language: str, text: str):
    """(ids, packed): packed is tone + 16 * place in the syllable, as Engine.kt takes it."""
    out = json.loads(run(language, text))
    return [int(i) for i in out["ids"]], [int(t) + 16 * int(p) for t, p in zip(out["tones"], out["places"])]
