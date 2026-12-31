"""Settings > Reading text > Abbreviations, "as written", for Russian: "5г." is "5 гэ", not "5 граммов". The front end of tiny-voca-ru writes out
units, years, centuries and addresses in several of its steps; here they become the names of their letters before it sees them."""
import re

_VOWELS = "аеёиоуыэюяaeiouy"
_LETTERS = "А-Яа-яЁё"
#: only before a sign or at the end: "15 с", but "5 с половиной"
_BARE = ("с", "В")
#: single letters that are no word of Russian by themselves
_LONE = re.compile(r"(?<![\w+'’./-])([гдзлмнпртфхцчшщ])(?![\w+'’/-])")

#: at the end these are no prepositions or particles: "дом б", "5 в."
_LAST = re.compile(r"(?<![\w+'’./-])([бвжкс])(?=[.!?…]?\s*$)")


def _tables():
	from tiny_voca_ru.frontend import tables
	return tables


def _names(word):
	"""кг: ка гэ; мин: мин; kg: KG, which the front end spells."""
	from .api import RUSSIAN_LETTER_NAMES
	if re.match("[A-Za-z]", word):
		return word if re.search(f"[{_VOWELS}]", word) else word.upper()
	if re.search(f"[{_VOWELS}]", word.lower()):
		return word
	return " ".join(RUSSIAN_LETTER_NAMES.get(c, c) for c in word.lower())


def lone_letters(text, goes_on=False):
	"""What is left of a unit when its number is read by another voice, or is not known to be a unit: "г" as гэ. `goes_on`: more follows ([GOES_ON])."""
	text = _LONE.sub(lambda m: _names(m[1]), text)
	return text if goes_on else _LAST.sub(lambda m: _names(m[1]), text)


def beside_digits(text):
	"""The letter of "дом 5б" and "кабинет б12", which are not words (б, в, к, с are) and not units."""
	# "-й", "-го": the number before it is read by another voice
	text = re.sub(r"^\s*[-‑]([а-яё]{1,3}(?![\w+-])|[а-яё]{4})", lambda m: _names(m[1]) if len(m[1]) == 1 else m[1], text)
	text = re.sub(r"(?<=\d)([бж])(?![\w+-])", lambda m: " " + _names(m[1]), text)
	text = re.sub(r"(?<![\w+'’./-])([бвгджзклмнпрстфхцчшщ])(?=\d)", lambda m: _names(m[1]) + " ", text)
	# "а1" would be "аодин"; "5й", "5ая" are left for the front end
	return re.sub(r"(?<=[А-Яа-яЁё])(?=\d)|(?<=\d)(?!(?:[йяех]|[ыио]й|[ао]я|[оы]е|о?го|о?му|ы[хм]|ми)(?!\w))(?=[А-Яа-яЁё])", " ", text)


#: put by the caller at the end of a piece after which another voice goes on: "встреча в" of "встреча в 10:30", where "в" is a word
GOES_ON = "\u2060"
_MONEY = r"\s?(?:руб|р\.|₽|₸|тенге|тг\b|доллар|евро|[$€£]|USD|EUR|RUB|KZT)"
_SPACE = "[ \u00a0\u202f]"
_ENDINGS = re.compile(r"(?<=\d)(ый|ий|ой|ая|яя|ое|ее|ые|ие|ых|их|ым|им|ого|его|го|ому|ему|му|ти|ми|й|я|е|х(?!\s*[=+*/^<>−-]))(?![\w'’-])")
_SQUARE = re.compile(r"(?P<before>\b(?:за|на)\s+)?(?<![\w²³])(?P<unit>км|дм|см|мм|м)(?P<power>[²³])")
_METRES = {"км": "километр", "дм": "дециметр", "см": "сантиметр", "мм": "миллиметр", "м": "метр"}


def _square(match):
	"""A unit whose number is not beside it: "цена за м²", or "м²" when another voice reads the number."""
	if re.search(r"\d\s*$", match.string[:match.start()]):
		return match[0]
	one, name = match["before"] or "", _METRES[match["unit"]]
	kind = "квадратн" if match["power"] == "²" else "кубическ"
	return f"{one}{kind}{'ый' if kind[-1] == 'н' else 'ий'} {name}" if one else f"{kind}{'ых' if kind[-1] == 'н' else 'их'} {name}ов"


def tidy(text, expand):
	"""Spellings that the front end of tiny-voca-ru takes apart wrongly: "5 000,00 руб.", "$1,234.00", "№5", "1ый", and "м²" without a number."""
	text = re.sub(rf"(?<![\d.,])\d{{1,3}}(?:{_SPACE}\d{{3}})+(?=[.,]\d{{1,2}}(?![\d.,]*\d))", lambda m: re.sub(_SPACE, "", m[0]), text)
	text = re.sub(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?=\.\d{1,2}(?![\d.,]*\d))", lambda m: m[0].replace(",", ""), text)
	# "ноль копеек" is said where the front end knows them
	text = re.sub(rf"(?<![\d.,])(\d+)[.,]00(?={_MONEY if not expand else _SPACE + '?(?:рубл|₸|тенге|тг|доллар|евро|KZT)'})", r"\1", text)
	text = re.sub(r"(?<=\d)(\s?(?:км|дм|см|мм|м))([23])(?![\w,.]*\w)", lambda m: m[1] + "²³"[int(m[2]) - 2], text)
	text = re.sub(r"№{2,}\s*", "номера ", text)
	text = re.sub(r"№\s*", "номер ", text)
	text = _ENDINGS.sub(r"-\1", text)
	return _SQUARE.sub(_square, text) if expand else _SQUARE.sub(
		lambda m: m[0] if re.search(r"\d\s*$", m.string[:m.start()]) else f"{m['before'] or ''}{_names(m['unit'])} в {'квадрате' if m['power'] == '²' else 'кубе'}", text)


def _patterns():
	tables = _tables()
	units = [u for u in (*tables.UNITS, *tables.SCALES, "г", "гг") if re.search("[^\\W\\d_]", u) and u not in _BARE and not re.search(r"[.\s°²³]", u)]
	some = "|".join(map(re.escape, sorted(set(units), key=len, reverse=True)))
	end = rf"(?P<dot>\.)?(?![\w{_LETTERS}])"
	number = re.compile(rf"(?<=\d)[ \u00a0\u202f]?(?P<unit>(?:кв\.\s?|куб\.\s?)?(?:{some})(?:[ \u00a0\u202f](?:{'|'.join(tables.SCALES)}|руб|р|USD|EUR|RUB)(?=[\s.,;!?)]|$))?(?:/(?:{some}|с))?)(?P<power>[²³])?{end}")
	bare = re.compile(rf"(?<=\d)(?P<power>)[ \u00a0\u202f]?(?P<unit>[{''.join(_BARE)}])(?P<dot>\.)?(?=\s*(?:[,;:!?)]|$))")
	return number, bare


_CENTURY = re.compile(r"(?P<before>\b[А-Яа-яё]+\s+)?(?<![\w-])(?P<n>[IVXLCХ]+(?:\s?[-–—]\s?[IVXLCХ]+)?)\s*(?P<noun>вв?)\.")
#: "и т. д.", "т.е.", "т. к."
_PAIR = re.compile(r"(?<![\w.])(т)\.\s?([дпекнч])\.(?!\w)")
#: "стр. 5", "кв. 3", "см. ниже": the stop ends no sentence
_SHORT = re.compile(r"(?<![\w.])([бвгджзйклмнпрстфхцчшщ]{2,4})\.(?=\s*(?:\d|[а-яё]))")
#: "7 мая 2026 г.": the front end says "года" after the year of a date by itself
_DATE_YEAR = re.compile(r"((?:\d\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+|\d\.\d{1,2}\.)\d{4}) гэ(?![\w])")
_made = None


def _finishes(text, end):
	return re.match(r"\s*$|\s+[А-ЯЁA-Z\"«(—]", text[end:]) is not None


def written(text, romans=None):
	"""`text` with its abbreviations as letters. `romans`: the front end's step for Roman numerals, which stay ordinals."""
	global _made
	if _made is None:
		_made = _patterns()

	def unit(m):
		words = " ".join(_names(w) for w in re.findall(r"[^\W\d_]+", m["unit"]))
		power = {"²": " в квадрате", "³": " в кубе"}.get(m["power"] or "", "")
		words += power
		return f" {words}" + ("." if m["dot"] and _finishes(m.string, m.end()) else "")

	def century(m):
		said = romans(f"{m['before'] or ''}{m['n']} {m['noun']}.").rstrip(".").rsplit(" ", 1)[0]
		return said + " " + _names(m["noun"]) + ("." if _finishes(m.string, m.end()) else "")

	for pattern in _made:
		text = pattern.sub(unit, text)
	if romans:
		text = _CENTURY.sub(century, text)
	text = _DATE_YEAR.sub(r"\1", text)
	text = _PAIR.sub(lambda m: f"{_names(m[1])} {_names(m[2])}" + ("." if _finishes(m.string, m.end()) else ""), text)
	text = _SHORT.sub(lambda m: _names(m[1]), text)
	# "г. Москва", "д. 5": the stop ends no sentence
	return re.sub(r"(?<![\w.])([гдзлмнпртфхцчшщ])\.(?=\s*\S)", lambda m: _names(m[1]) if not re.match(r"[а-яё]\.", m.string[m.end():].lstrip()) else m[0], text)


def install(module, expand):
	"""The front end's own steps for abbreviations: its tables without the shortened words, and no addresses. Signs (%, $, °) stay."""
	tables = _tables()
	if not hasattr(module, "_tvf_steps"):
		module._tvf_steps = {n: getattr(module, n) for n in ("abbreviations", "places", "standalone", "UNITS", "SCALES", "BARE")}
	for name, value in module._tvf_steps.items():
		setattr(module, name, value)
	if expand:
		return
	module.abbreviations = module.places = module.standalone = lambda text: text
	module.UNITS = {u: v for u, v in tables.UNITS.items() if not re.search("[^\\W\\d_]", u.replace("°C", "°").replace("°С", "°"))}
	module.SCALES, module.BARE = {"\0": ""}, frozenset("\0")
