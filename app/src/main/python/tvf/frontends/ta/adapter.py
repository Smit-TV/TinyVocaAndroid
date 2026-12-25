"""Tiny Voca Fast for Android: the Tamil voice of RL10x/tiny-voca-indic-30m (see ../indic)."""
from tvf.frontends.indic import NothingToPronounce, Reader, SYMBOLS  # noqa: F401

_reader = Reader("ta", 'ta',
                 dict(point='புள்ளி', minus='மைனஸ்', percent='சதவீதம்', rupees='ரூபாய்'),
                 {".": "டாட்", "/": "ஸ்லாஷ்", "@": "அட்", "-": "ஹைபன்", "_": "அண்டர்ஸ்கோர்", ":": "கோலன்", "?": "கேள்விக்குறி", "=": "சமம்",
                  "&": "மற்றும்", "%": "சதவீதம்", "#": "ஹேஷ்", "+": "பிளஸ்", "~": "டில்டே", "<": "சிறியது", ">": "பெரியது"},
                 # the vowel signs and marks, which one hears when typing
                 {"ா": "ஆ குறி", "ி": "இ குறி", "ீ": "ஈ குறி", "ு": "உ குறி", "ூ": "ஊ குறி", "ெ": "எ குறி", "ே": "ஏ குறி", "ை": "ஐ குறி",
                  "ொ": "ஒ குறி", "ோ": "ஓ குறி", "ௌ": "ஔ குறி", "்": "மேல் புள்ளி", "ஃ": "ஆய்த எழுத்து"})
phonemize, expand, frontend_fingerprint, LETTERS = _reader.phonemize, _reader.expand, _reader.frontend_fingerprint, _reader.LETTERS
