"""Tiny Voca Fast for Android: the Marathi voice of RL10x/tiny-voca-indic-30m (see ../indic)."""
from tvf.frontends.indic import NothingToPronounce, Reader, SYMBOLS  # noqa: F401

_reader = Reader("mr", None,
                 dict(point='पॉइंट्', minus='मायनस', percent='टक्के', rupees='रुपये'),
                 {".": "डॉट्", "/": "स्लॅश्", "@": "ॲट्", "-": "हायफन", "_": "अंडरस्कोर", ":": "कोलन", "?": "प्रश्नचिन्ह", "=": "बरोबर",
                  "&": "आणि", "%": "टक्के", "#": "हॅश्", "+": "प्लस", "~": "टिल्ड", "<": "लहान", ">": "मोठे"},
                 # the vowel signs and marks, which one hears when typing
                 {"ा": "काना", "ि": "पहिली वेलांटी", "ी": "दुसरी वेलांटी", "ु": "पहिला उकार", "ू": "दुसरा उकार", "ृ": "ऋकार", "े": "मात्रा",
                  "ै": "दोन मात्रा", "ो": "काना मात्रा", "ौ": "काना दोन मात्रा", "ॅ": "चंद्र", "ॉ": "काना चंद्र", "ं": "अनुस्वार",
                  "ँ": "चंद्रबिंदू", "ः": "विसर्ग", "़": "नुक्ता", "्": "हलंत", "।": "पूर्णविराम"})
phonemize, expand, frontend_fingerprint, LETTERS = _reader.phonemize, _reader.expand, _reader.frontend_fingerprint, _reader.LETTERS
