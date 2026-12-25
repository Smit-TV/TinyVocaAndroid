"""Tiny Voca Fast for Android: the Odia voice of RL10x/tiny-voca-indic-30m (see ../indic)."""
from tvf.frontends.indic import NothingToPronounce, Reader, SYMBOLS  # noqa: F401

_reader = Reader("or", 'or',
                 dict(point='ପଏଣ୍ଟ', minus='ମାଇନସ୍', percent='ପ୍ରତିଶତ', rupees='ଟଙ୍କା'),
                 {".": "ଡଟ୍", "/": "ସ୍ଲାସ୍", "@": "ଆଟ୍", "-": "ହାଇଫେନ୍", "_": "ଅଣ୍ଡରସ୍କୋର୍", ":": "କୋଲନ୍", "?": "ପ୍ରଶ୍ନ ଚିହ୍ନ", "=": "ସମାନ",
                  "&": "ଏବଂ", "%": "ପ୍ରତିଶତ", "#": "ହାସ୍", "+": "ପ୍ଲସ୍", "~": "ଟିଲ୍ଡା", "<": "ଛୋଟ", ">": "ବଡ଼"},
                 # the vowel signs and marks, which one hears when typing
                 {"ା": "ଆ ମାତ୍ରା", "ି": "ଇ ମାତ୍ରା", "ୀ": "ଈ ମାତ୍ରା", "ୁ": "ଉ ମାତ୍ରା", "ୂ": "ଊ ମାତ୍ରା", "ୃ": "ଋ ମାତ୍ରା", "େ": "ଏ ମାତ୍ରା",
                  "ୈ": "ଐ ମାତ୍ରା", "ୋ": "ଓ ମାତ୍ରା", "ୌ": "ଔ ମାତ୍ରା", "ଂ": "ଅନୁସ୍ୱାର", "ଁ": "ଚନ୍ଦ୍ରବିନ୍ଦୁ", "ଃ": "ବିସର୍ଗ", "୍": "ହଳନ୍ତ",
                  "଼": "ତଳ ବିନ୍ଦୁ", "।": "ପୂର୍ଣ୍ଣଚ୍ଛେଦ"})
phonemize, expand, frontend_fingerprint, LETTERS = _reader.phonemize, _reader.expand, _reader.frontend_fingerprint, _reader.LETTERS
