"""Tiny Voca Fast for Android: the Punjabi voice of RL10x/tiny-voca-indic-30m (see ../indic)."""
from tvf.frontends.indic import NothingToPronounce, Reader, SYMBOLS  # noqa: F401

_reader = Reader("pa", 'pa',
                 dict(point='ਪੁਆਇੰਟ', minus='ਮਾਈਨਸ', percent='ਪ੍ਰਤੀਸ਼ਤ', rupees='ਰੁਪਏ'),
                 {".": "ਡਾਟ", "/": "ਸਲੈਸ਼", "@": "ਐਟ", "-": "ਹਾਈਫਨ", "_": "ਅੰਡਰਸਕੋਰ", ":": "ਕੋਲਨ", "?": "ਪ੍ਰਸ਼ਨ ਚਿੰਨ੍ਹ", "=": "ਬਰਾਬਰ",
                  "&": "ਅਤੇ", "%": "ਪ੍ਰਤੀਸ਼ਤ", "#": "ਹੈਸ਼", "+": "ਪਲੱਸ", "~": "ਟਿਲਡਾ", "<": "ਛੋਟਾ", ">": "ਵੱਡਾ"},
                 # the vowel signs and marks, which one hears when typing
                 {"ਾ": "ਕੰਨਾ", "ਿ": "ਸਿਹਾਰੀ", "ੀ": "ਬਿਹਾਰੀ", "ੁ": "ਔਂਕੜ", "ੂ": "ਦੁਲੈਂਕੜ", "ੇ": "ਲਾਂਵ", "ੈ": "ਦੁਲਾਂਵ", "ੋ": "ਹੋੜਾ",
                  "ੌ": "ਕਨੌੜਾ", "ੰ": "ਟਿੱਪੀ", "ਂ": "ਬਿੰਦੀ", "ੱ": "ਅੱਧਕ", "਼": "ਪੈਰ ਬਿੰਦੀ", "੍": "ਹਲੰਤ", "।": "ਡੰਡੀ"})
phonemize, expand, frontend_fingerprint, LETTERS = _reader.phonemize, _reader.expand, _reader.frontend_fingerprint, _reader.LETTERS
