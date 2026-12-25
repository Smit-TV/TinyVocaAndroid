"""Deterministic written-form normalization for the Danish training baseline.

The same function is used before phonemization and for ASR comparisons. It is
not a general Danish text-understanding system. In particular, equipment codes
are read as letters followed by a cardinal number (E17 -> E sytten), decimal
fractional digits are read individually, and plain integers use the common-
gender counting form (1 -> en). Domain-specific spoken forms can be supplied
as words by the caller.

The supported num2words release is pinned in the kit's requirements. Changing
these rules requires changing the Danish language-profile version, and making
new annotations/checkpoints rather than mixing tokenizations in one run.
"""

import re
import unicodedata

NORMALIZER_VERSION = "da-written-v2:generated-components:num2words-0.5.14"

_DIGITS = ("nul", "en", "to", "tre", "fire", "fem", "seks", "syv", "otte", "ni")
_MONTHS = ("", "januar", "februar", "marts", "april", "maj", "juni", "juli", "august",
           "september", "oktober", "november", "december")
_UNITS = {
    "kwh": "kilowatttimer", "kw": "kilowatt", "kg": "kilogram", "mm": "millimeter",
    "cm": "centimeter", "km": "kilometer", "hz": "hertz", "kpa": "kilopascal",
    "mpa": "megapascal", "m²": "kvadratmeter", "m³": "kubikmeter",
}


def _num2words(number, **kwargs):
    try:
        from num2words import num2words
    except ImportError as error:
        raise RuntimeError("Danish normalization requires num2words==0.5.14") from error
    value = num2words(number, lang="da", **kwargs)
    # Repairs apply ONLY to a newly generated number, never to input prose.
    # NST/DDO: tredivte; IQSH Danish glossary: enogtredivte. num2words 0.5.14
    # incorrectly appends "te" to the unchanged cardinal stem "tredive".
    if kwargs.get("to") == "ordinal" and 30 <= int(number) <= 39:
        value = re.sub(r"tredivete$", "tredivte", value)
    # 60 is tres, while 50 is halvtreds. Keep the latter's spelling intact.
    if not kwargs and 60 <= int(number) <= 69:
        value = re.sub(r"treds$", "tres", value)
    return value


def cardinal(number):
    """Cardinal counting form, with explicit generated numeric components.

    Danish Language Council rule 19.4: numbers under 100 are one orthographic
    word; hundred/thousand components are separate. Building from the integer
    avoids guessing boundaries inside num2words' erroneous compound strings.
    Common-gender final counting form is en; et precedes hundred/thousand.
    No written word from the caller is split or rewritten by this function.
    """
    number = int(number)
    if number < 0:
        return "minus " + cardinal(-number)
    if number == 1:
        return "en"
    if number >= 10**12:
        return " ".join(_DIGITS[int(digit)] for digit in str(number))
    if number < 100:
        return _num2words(number)
    for scale, singular, plural, one in (
        (10**9, "milliard", "milliarder", "en"),
        (10**6, "million", "millioner", "en"),
        (1000, "tusinde", "tusinde", "et"),
        (100, "hundrede", "hundrede", "et"),
    ):
        if number >= scale:
            count, remainder = divmod(number, scale)
            head = (one if count == 1 else cardinal(count)) + " " + (singular if count == 1 else plural)
            if remainder:
                head += (" og " if remainder < 100 else " ") + cardinal(remainder)
            return head
    raise AssertionError("unreachable numeric expansion")


def _ordinal_day(day):
    day = int(day)
    if not 1 <= day <= 31:
        raise ValueError(f"invalid Danish day ordinal {day!r}; expected 1..31")
    return _num2words(day, to="ordinal")


def _year(year):
    """Keep the established century reading where applicable, without compounds."""
    year = int(year)
    century, remainder = divmod(year, 100)
    if not century % 10:
        return cardinal(year)
    head = ("et" if century == 1 else cardinal(century)) + " hundrede"
    return head + (" " + cardinal(remainder) if remainder else "")


def _date(match):
    day, month, year = (int(match[name]) for name in ("day", "month", "year"))
    # Validate the calendar date, so invalid dates are not silently reinterpreted.
    from datetime import date
    try:
        date(year, month, day)
    except ValueError as error:
        raise ValueError(f"invalid Danish date {match[0]!r}") from error
    return f"{_ordinal_day(day)} {_MONTHS[month]} {_year(year)}"


def _clock(match):
    hour, minute = int(match["hour"]), int(match["minute"])
    if hour > 23 or minute > 59:
        raise ValueError(f"invalid Danish clock time {match[0]!r}")
    if minute == 0:
        return cardinal(hour)
    return cardinal(hour) + (" nul " if minute < 10 else " ") + cardinal(minute)


def _number(match):
    integer = match["integer"].replace(".", "")
    # Leading zeros are meaningful in identifiers: 007 -> nul nul syv.
    spoken = " ".join(_DIGITS[int(x)] for x in integer) if len(integer) > 1 and integer[0] == "0" else cardinal(integer)
    if match["fraction"] is not None:
        spoken += " komma " + " ".join(_DIGITS[int(x)] for x in match["fraction"])
    if match["sign"] in ("-", "−"):
        spoken = "minus " + spoken
    elif match["sign"] == "+":
        spoken = "plus " + spoken
    return spoken


def normalize_danish_text(text):
    """Expand explicitly supported numbers/units, preserving æ/ø/å and case.

    Dates use DD.MM.YYYY or DD/MM/YYYY; clocks use HH:MM. Thousands use a
    period and decimals a comma. Unsupported forms remain visible rather
    than guessing their semantics; the final frontend check records phones.
    """
    text = unicodedata.normalize("NFC", str(text))
    # NFKC in text.normalize_text turns superscripts into ordinary digits.
    text = re.sub(r"(?<![A-Za-zÆØÅæøå])m([23])(?!\w)", lambda m: "kvadratmeter" if m[1] == "2" else "kubikmeter", text)
    text = re.sub(r"°\s*C\b", " grader Celsius", text, flags=re.IGNORECASE)
    text = text.replace("°", " grader").replace("%", " procent")
    text = re.sub(r"(?<!\d)(?P<day>\d{1,2})([./])(?P<month>\d{1,2})\2(?P<year>\d{4})(?!\d)", _date, text)
    month_pattern = "|".join(_MONTHS[1:])
    text = re.sub(r"\b(\d{1,2})\.\s+(" + month_pattern + r")\b",
                  lambda m: _ordinal_day(m[1]) + " " + m[2], text, flags=re.IGNORECASE)
    text = re.sub(r"\b(" + month_pattern + r")\s+(\d{4})\b",
                  lambda m: m[1] + " " + _year(m[2]), text, flags=re.IGNORECASE)
    text = re.sub(r"(?<!\d)(?P<hour>\d{1,2}):(?P<minute>\d{2})(?!\d)", _clock, text)
    # Keep manufacturer codes deterministic, without inventing a pronunciation
    # dictionary: E17 becomes the letter E followed by the number seventeen.
    text = re.sub(r"(?<=[A-Za-zÆØÅæøå])(?=\d)", " ", text)
    text = re.sub(r"(?<=\d)(?=[A-Za-zÆØÅæøå])", " ", text)
    for unit, words in sorted(_UNITS.items(), key=lambda item: -len(item[0])):
        text = re.sub(r"(?<!\w)" + re.escape(unit) + r"(?!\w)", words, text, flags=re.IGNORECASE)
    pattern = (r"(?<![\w\d])(?P<sign>[+−-]?)(?P<integer>\d{1,3}(?:\.\d{3})+|\d+)"
               r"(?:,(?P<fraction>\d+))?(?!\d)")
    text = re.sub(pattern, _number, text)
    return re.sub(r"\s+", " ", text).strip()
