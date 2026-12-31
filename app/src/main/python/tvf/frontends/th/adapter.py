"""Tiny Voca Fast for Android: what api.py needs of the Thai reader of Xajja TTS (Eggchad; Apache-2.0), which is in normal.py, syllables.py and
latin.py. The author's program refuses a text that it cannot read with certainty; here all of it is said: such a text is cut into smaller parts,
and the part that is refused is read plainly, word by word, digit by digit. Signs and addresses are read in words, letters by their full names."""
import re
import unicodedata
from types import SimpleNamespace

from . import normal, syllables
from .spoken import spoken  # noqa: F401  api.py asks for it

WB = normal.WB
SYMBOLS = syllables.SYMBOLS + [s + "." for s in syllables.SYMBOLS]  # "k." ends a syllable
_ID = {symbol: i for i, symbol in enumerate(syllables.SYMBOLS)}
_CODA = len(_ID)
LETTERS = dict(pair.split("=") for pair in (
    "ก=กอ ไก่;ข=ขอ ไข่;ฃ=ขอ ขวด;ค=คอ ควาย;ฅ=คอ คน;ฆ=คอ ระฆัง;ง=งอ งู;จ=จอ จาน;ฉ=ฉอ ฉิ่ง;ช=ชอ ช้าง;ซ=ซอ โซ่;ฌ=ชอ เฌอ;ญ=ยอ หญิง;ฎ=ดอ ชฎา;ฏ=ตอ ปฏัก;ฐ=ถอ ฐาน;"
    "ฑ=ทอ มณโฑ;ฒ=ทอ ผู้เฒ่า;ณ=นอ เณร;ด=ดอ เด็ก;ต=ตอ เต่า;ถ=ถอ ถุง;ท=ทอ ทหาร;ธ=ทอ ธง;น=นอ หนู;บ=บอ ใบไม้;ป=ปอ ปลา;ผ=ผอ ผึ้ง;ฝ=ฝอ ฝา;พ=พอ พาน;ฟ=ฟอ ฟัน;"
    "ภ=พอ สำเภา;ม=มอ ม้า;ย=ยอ ยักษ์;ร=รอ เรือ;ล=ลอ ลิง;ว=วอ แหวน;ศ=สอ ศาลา;ษ=สอ ฤๅษี;ส=สอ เสือ;ห=หอ หีบ;ฬ=ลอ จุฬา;อ=ออ อ่าง;ฮ=ฮอ นกฮูก;ฤ=ตัว รึ;ฦ=ตัว ลึ;"
    "ะ=สระ อะ;ั=ไม้หันอากาศ;า=สระ อา;ำ=สระ อำ;ิ=สระ อิ;ี=สระ อี;ึ=สระ อึ;ื=สระ อือ;ุ=สระ อุ;ู=สระ อู;ฺ=พินทุ;เ=สระ เอ;แ=สระ แอ;โ=สระ โอ;ใ=สระ ไอ ไม้ม้วน;"
    "ไ=สระ ไอ ไม้มลาย;ๅ=ลากข้างยาว;ๆ=ไม้ยมก;็=ไม้ไต่คู้;่=ไม้เอก;้=ไม้โท;๊=ไม้ตรี;๋=ไม้จัตวา;์=การันต์;ํ=นิคหิต;ฯ=ไปยาลน้อย;฿=บาท").split(";"))
_SIGNS = {"\\": "แบ็กสแลช", "_": "ขีดล่าง", "=": "เท่ากับ", "#": "ชาร์ป", "~": "ตัวหนอน", "*": "ดอกจัน", "|": "ไปป์", "^": "แคเรต", "<": "น้อยกว่า", ">": "มากกว่า",
          "§": "มาตรา", "©": "ลิขสิทธิ์", "®": "เครื่องหมายการค้าจดทะเบียน", "™": "เครื่องหมายการค้า", "±": "บวกลบ", "≤": "น้อยกว่าหรือเท่ากับ", "≥": "มากกว่าหรือเท่ากับ",
          "≠": "ไม่เท่ากับ", "≈": "ประมาณ", "÷": "หาร", "→": "ลูกศรขวา", "←": "ลูกศรซ้าย", "•": "จุด", "√": "รากที่สอง", "∞": "อนันต์", "µ": "ไมโคร", "−": "ลบ"}
# those that the reader knows only next to a number, or between numbers
_BESIDE = {"/": "ทับ", "%": "เปอร์เซ็นต์", "°": "องศา", "฿": "บาท", "$": "ดอลลาร์", "€": "ยูโร", "£": "ปอนด์", "¥": "เยน", "&": "และ", "+": "บวก", "×": "คูณ", "@": "แอท"}
_IN_ADDRESS = {**_SIGNS, **_BESIDE, ".": "จุด", "-": "ขีด", ":": "โคลอน", "?": "เครื่องหมายคำถาม", ",": "จุลภาค", "!": "อัศเจรีย์", ";": "อัฒภาค"}
_SAID = re.compile("[" + re.escape("".join(_SIGNS)) + "]")
_ALONE = re.compile(r"(?<!\S)[/%°฿$€£¥](?!\S)|(?<=[^\W\d]) ?/ ?(?=[^\W\d]{2})|[%฿$€£¥°](?![\s\d,.])(?<!\d.)|/(?=\D|$)|(?<!\d)/")
_ADDRESS = re.compile(r"(?:https?://|www\.)[!-~]+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?<![\w.@-])(?:[A-Za-z0-9][A-Za-z0-9-]*\.)+[A-Za-z]{2,}(?:[/?#][!-~]*)?(?![\w@])", re.ASCII)
_KM = re.compile(r"(?<=\d)( ?)(?:km/h|กม\./ชม\.)")  # a unit of the reader's own
_FOREIGN = str.maketrans({"ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ø": "o", "Ø": "O", "ß": "ss", "æ": "e", "Æ": "E", "œ": "e", "Œ": "E", "ı": "i", "ð": "d",
                          "Ð": "D", "þ": "t", "Þ": "T"})
_KEPT = set(".,?!;:—–-()[]{}…\"“”„«»'‘’` \n" + WB) | set(_BESIDE)
_MARKS = ",.?!;:—"
_words = None


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "xajja-0.1"


def prepare(voices):
    """The list of words comes with the first voice, and by itself for the later ones."""
    global _words
    if _words is None:
        alone = voices / "th-words" / "words.txt.gz"
        _words = syllables.Words(alone if alone.exists() else voices / "th-xajja" / "words.txt.gz")


def expand(on):
    """Settings > Abbreviations: in full, or as written."""
    normal.expand = on


MOST = 150  # symbols: the voice learned from texts of up to 159
_ENDS = re.compile(r"(?<=[?!…])[\"”’)]*\s+|\n+")
_SPACE = re.compile(r"(?<=[ก-ฯะ-ๅ็-์])(?<!ๆ) (?=[ก-ฮเ-ไ])")  # between two Thai words, neither a number nor an abbreviation


def sentences(text):
    """Thai has no full stop: a text is cut at its spaces, the first part short, so that the voice begins soon"""
    out = []
    for part in _ENDS.split(text):
        part, start = " ".join(part.split()), 0
        for space in _SPACE.finditer(part):
            if space.start() - start >= (45 if out else 25) and len(part) - space.end() >= 10:
                out.append(part[start:space.start()])
                start = space.end()
        out.append(part[start:])
    return [part for part in out if part.strip()]


def shorter(text):
    """Two parts, cut near the middle: at a space, else between two words. None where a cut would change what is said."""
    middle = len(text) / 2
    cuts = [m.start() for m in _SPACE.finditer(text)]
    if not cuts:
        for run in re.finditer("[ก-ๅ็-์]+", text):
            at = run.start()
            for word in _words.segment(run[0])[:-1]:
                at += len(word)
                cuts.append(at)
    if not cuts:
        cuts = [m.start() for m in re.finditer(r"(?<=[^\d.\s]) (?=[^\d\s])|(?<=[A-Za-zก-๎]) (?=\d)", text)]
    if not cuts:
        return None
    cut = min(cuts, key=lambda k: abs(k - middle))
    return [text[:cut], text[cut:]]


class _Out:
    """What the voice reads (g2p.rs)"""

    def __init__(self):
        self.ids, self.stress, self.last, self.count = [], [], None, 0

    def mark(self, symbol):
        self.ids.append(_ID[symbol])
        self.stress.append(0)
        self.last = None  # the word that ๆ repeats; none after a mark or a space

    def word(self, written, said):
        if not said:
            raise normal.Refusal("no_pronunciation", written)
        if self.stress and self.stress[-1]:
            self.ids.append(_ID["<sp>"])
            self.stress.append(0)
        for onset, glide, vowel, coda, second, tone in said:
            ids = [_ID[x] for x in (onset, glide, vowel) if x] + [_ID[x] + _CODA for x in (coda, second) if x]
            self.ids += ids
            self.stress += [tone] * len(ids)
        self.last = written, said
        self.count += 1

    def text(self, text):
        for run in re.findall("ๆ|[^ๆ" + WB + "]+", text):
            if run != "ๆ":
                for w in _words.segment(run):
                    self.word(w, _words.look_up(w))
            elif self.last is None:
                raise normal.Refusal("repeat_without_word", text)
            else:
                w, said = self.last
                part = _words.last_part(w, said) if w else w
                self.word(part, said if part == w else _words.look_up(part))

    def pieces(self, pieces):
        for piece in pieces:
            if isinstance(piece, str):
                self.text(piece)
            elif isinstance(piece, tuple):
                self.mark("<phr>" if piece[0] == " " else piece[0])
            else:
                self.word("", [syllables.parse(s) if isinstance(s, str) else s for s in piece])


def _read(text):
    out = _Out()
    out.pieces(normal.pieces(text, _words))
    return out


def _address(match):
    said = []
    for part in re.findall(r"[A-Za-z]+|[0-9]+|\S", match[0]):
        if part.isdigit():
            said.append(WB.join(normal.digit_words(part) if part[0] == "0" else normal.num_words(part)))
        elif part == "www":
            said.append(WB.join(["ดับเบิลยู"] * 3))
        else:
            said.append(_IN_ADDRESS.get(part, part))
    return " " + WB.join(said) + " "


def _prepared(text):
    """Signs in words and letters of other languages without their marks, or out"""
    text = _ADDRESS.sub(lambda m: _address(m) if m[0][-1] not in ".,!?;:)" else _address(re.match(r".*[^.,!?;:)]", m[0])) + m[0][len(re.match(
        r".*[^.,!?;:)]", m[0])[0]):], text)
    text = _KM.sub("กิโลเมตรต่อชั่วโมง", text)
    text = _SAID.sub(lambda m: f"{WB}{_SIGNS[m[0]]}{WB}", text)
    text = _ALONE.sub(lambda m: f"{WB}{_BESIDE[m[0].strip()]}{WB}", text)
    out = []
    for c in text.translate(_FOREIGN):
        if c.isascii() and c.isalnum() or c in _KEPT or "ก" <= c <= "๙":
            out.append(c)
        elif c.isdecimal():
            out.append(str(int(c)))
        else:
            out.append("".join(x for x in unicodedata.normalize("NFKD", c) if x.isascii() and x.isalnum() or x == "ํ" or x == "า") or " ")
    return "".join(out)


def _plainly(text, out):
    """A part that the reader refuses: Thai runs, numbers, Latin words, one after the other"""
    for part in re.findall(r"[ก-๎]+|\d+(?:[.,]\d+)*|[A-Za-z]+|[^\s]", text):
        try:
            if part[0].isdecimal():
                out.text(WB.join(normal.num_words(part) if part.count(".") < 2 else [w for n in re.findall(r"\d+|\.", part) for w in (
                    ["จุด"] if n == "." else normal.num_words(n))]))
            elif part[0].isascii() and part.isalpha():
                out.pieces(normal.pieces(part, _words))
            elif "ก" <= part[0] <= "๎":
                try:
                    out.text(part)
                except normal.Refusal:
                    for c in part:
                        out.text(LETTERS.get(c, "").replace(" ", WB))
            elif part in _MARKS and not (part == ":" and re.search(r"\d:\d", text)):
                if out.ids and out.ids[-1] > 3:
                    out.mark(part)
            elif part in _IN_ADDRESS:
                out.text(_IN_ADDRESS[part])
        except normal.Refusal:
            pass


def _parts(text):
    """What is said of a text, cut where the reader refuses it"""
    try:
        return [_read(text)]
    except normal.Refusal:
        pass
    cuts = [m.start() for m in re.finditer(r"\s+(?!\s|$)", text) if m.start()]
    if cuts:
        cut = min(cuts, key=lambda k: abs(2 * k - len(text)))
        return _parts(text[:cut]) + _parts(text[cut:])
    out = _Out()
    _plainly(text, out)
    return [out]


def phonemize(text):
    ids, stress = [_ID["<bos>"]], [0]
    for part in _parts(_prepared(text)):
        if part.count:
            if len(ids) > 1 and stress[-1]:
                ids.append(_ID["<phr>"])
                stress.append(0)
            ids += part.ids
            stress += part.stress
    if len(ids) == 1:
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=[*ids, _ID["<eos>"]], stress=[*stress, 0])
