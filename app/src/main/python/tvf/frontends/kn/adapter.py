"""Tiny Voca Fast for Android: the Kannada voice of RL10x/tiny-voca-indic-30m (see ../indic)."""
from tvf.frontends.indic import NothingToPronounce, Reader, SYMBOLS  # noqa: F401

_reader = Reader("kn", 'kn',
                 dict(point='ಪಾಯಿಂಟ್', minus='ಮೈನಸ್', percent='ಶೇಕಡಾ', rupees='ರೂಪಾಯಿ'),
                 {".": "ಡಾಟ್", "/": "ಸ್ಲ್ಯಾಶ್", "@": "ಆಟ್", "-": "ಹೈಫನ್", "_": "ಅಂಡರ್ಸ್ಕೋರ್", ":": "ಕೋಲನ್", "?": "ಪ್ರಶ್ನಾರ್ಥಕ ಚಿಹ್ನೆ",
                  "=": "ಸಮ", "&": "ಮತ್ತು", "%": "ಶೇಕಡಾ", "#": "ಹ್ಯಾಶ್", "+": "ಪ್ಲಸ್", "~": "ಟಿಲ್ಡ್", "<": "ಚಿಕ್ಕದು", ">": "ದೊಡ್ಡದು"},
                 # the vowel signs and marks, which one hears when typing
                 {"ಾ": "ಆ ಚಿಹ್ನೆ", "ಿ": "ಇ ಚಿಹ್ನೆ", "ೀ": "ಈ ಚಿಹ್ನೆ", "ು": "ಉ ಚಿಹ್ನೆ", "ೂ": "ಊ ಚಿಹ್ನೆ", "ೃ": "ಋ ಚಿಹ್ನೆ", "ೆ": "ಎ ಚಿಹ್ನೆ",
                  "ೇ": "ಏ ಚಿಹ್ನೆ", "ೈ": "ಐ ಚಿಹ್ನೆ", "ೊ": "ಒ ಚಿಹ್ನೆ", "ೋ": "ಓ ಚಿಹ್ನೆ", "ೌ": "ಔ ಚಿಹ್ನೆ", "ಂ": "ಅನುಸ್ವಾರ", "ಃ": "ವಿಸರ್ಗ",
                  "್": "ವಿರಾಮ"})
phonemize, expand, frontend_fingerprint, LETTERS = _reader.phonemize, _reader.expand, _reader.frontend_fingerprint, _reader.LETTERS
