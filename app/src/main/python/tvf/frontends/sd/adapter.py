"""Tiny Voca Fast for Android: the Sindhi voice of RL10x/tiny-voca-indic-30m (see ../indic)."""
from tvf.frontends.indic import NothingToPronounce, Reader, SYMBOLS  # noqa: F401

_reader = Reader("sd", None,
                 dict(point='पॉइंट', minus='माइनस', percent='परसेंट', rupees='रुपया'),
                 {".": "डॉट", "/": "स्लैश", "@": "ऐट", "-": "हाइफ़न", "_": "अंडरस्कोर", ":": "कोलन", "?": "सुवाल जो निशान", "=": "बराबर",
                  "&": "ऐं", "%": "परसेंट", "#": "हैश", "+": "प्लस", "~": "टिल्डा", "<": "नंढो", ">": "वॾो"},
                 # the vowel signs and marks, which one hears when typing
                 {"ा": "आ जी मात्रा", "ि": "इ जी मात्रा", "ी": "ई जी मात्रा", "ु": "उ जी मात्रा", "ू": "ऊ जी मात्रा", "ृ": "ऋ जी मात्रा",
                  "े": "ए जी मात्रा", "ै": "ऐ जी मात्रा", "ो": "ओ जी मात्रा", "ौ": "औ जी मात्रा", "ं": "अनुस्वार", "ँ": "चंद्रबिंदु",
                  "ः": "विसर्ग", "़": "नुक़्ता", "्": "हलंत", "।": "पूर्ण विराम"})
phonemize, expand, frontend_fingerprint, LETTERS = _reader.phonemize, _reader.expand, _reader.frontend_fingerprint, _reader.LETTERS
